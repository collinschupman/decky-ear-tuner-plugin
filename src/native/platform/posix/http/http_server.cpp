#include "platform/posix/http/http_server.h"

#include "ear_tuner/focus_types.h"
#include "http/http_parse.h"

#ifndef _WIN32
#include <sys/stat.h>
#include <sys/un.h>
#endif
#include <cerrno>
#include <cstring>
#include <iostream>

#include <algorithm>
#include <cctype>
#include <chrono>
#include <limits>
#include <string>

namespace {

using Clock = std::chrono::steady_clock;
constexpr auto kClientTimeout = std::chrono::milliseconds(500);
constexpr int kStopPollMilliseconds = 50;
constexpr size_t kMaximumRequestBytes = 4096;

bool ValidControlToken(const std::string &token)
{
    return token.size() == 64 && token.find_first_not_of("0123456789abcdef") == std::string::npos;
}

bool Authenticated(const std::string &request, const std::string &token)
{
    size_t position = request.find("\r\n");
    bool authorized = false;
    while (position != std::string::npos) {
        position += 2;
        const auto end = request.find("\r\n", position);
        if (end == position) {
            return authorized;
        }
        const auto separator = request.find(':', position);
        if (end == std::string::npos || separator == std::string::npos || separator >= end) {
            return false;
        }
        std::string name = request.substr(position, separator - position);
        if (name.empty() ||
            name.find_first_not_of(
                "!#$%&'*+-.^_`|~0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz") !=
                std::string::npos) {
            return false;
        }
        for (auto &ch : name) {
            ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
        }
        if (name == "origin") {
            return false;
        }
        if (name == "authorization") {
            if (authorized) {
                return false;
            }
            const auto first = request.find_first_not_of(" \t", separator + 1);
            const auto last = request.find_last_not_of(" \t", end - 1);
            if (first == std::string::npos || last == std::string::npos || first > last ||
                last - first + 1 != 7 + token.size()) {
                return false;
            }
            std::string scheme = request.substr(first, 7);
            for (auto &ch : scheme) {
                ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
            }
            if (scheme != "bearer ") {
                return false;
            }
            unsigned char difference = 0;
            for (size_t i = 0; i < token.size(); ++i) {
                difference |= static_cast<unsigned char>(request[first + 7 + i] ^ token[i]);
            }
            if (difference != 0) {
                return false;
            }
            authorized = true;
        }
        position = end;
    }
    return false;
}

bool IsDiagnosticsRequest(const std::string &request)
{
    constexpr char prefix[] = "GET /api/v1/diagnostics HTTP/";
    return request.compare(0, sizeof(prefix) - 1, prefix) == 0;
}

std::string DiagnosticsResponse(const std::string &body)
{
    return "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: " +
           std::to_string(body.size()) +
           "\r\nX-Ear-Tuner-API-Version: 1\r\nX-Ear-Tuner-Auth: bearer\r\n\r\n" + body;
}

bool MakeNonblocking(HttpSocket::Handle fd)
{
    if (!HttpSocket::Nonblocking(fd)) {
        std::cerr << "native http nonblocking setup failed: " << HttpSocket::ErrorMessage() << "\n";
        return false;
    }
    return true;
}

bool WaitForClient(HttpSocket::Handle fd, short events, const PosixHttpServerState &state,
                   Clock::time_point deadline)
{
    while (!state.mStopRequested.load(std::memory_order_relaxed)) {
        const auto remaining =
            std::chrono::duration_cast<std::chrono::milliseconds>(deadline - Clock::now());
        if (remaining.count() <= 0) {
            std::cerr << "native http client deadline exceeded\n";
            return false;
        }
        HttpSocket::PollDescriptor descriptor{fd, events, 0};
        const int result = HttpSocket::Poll(
            &descriptor,
            static_cast<int>(std::min<int64_t>(remaining.count(), kStopPollMilliseconds)));
        if (result > 0) {
            if (descriptor.revents & events) {
                return true;
            }
            std::cerr << "native http client disconnected\n";
            return false;
        }
        if (result < 0 && !HttpSocket::Retryable()) {
            std::cerr << "native http client poll failed: " << HttpSocket::ErrorMessage() << "\n";
            return false;
        }
    }
    return false;
}

bool ReadRequest(HttpSocket::Handle fd, const PosixHttpServerState &state,
                 Clock::time_point deadline, std::string &request)
{
    while (request.size() < kMaximumRequestBytes) {
        if (!WaitForClient(fd, POLLIN, state, deadline)) {
            return false;
        }
        char buffer[512];
        const auto received = recv(
            fd, buffer,
            static_cast<int>(std::min(sizeof(buffer), kMaximumRequestBytes - request.size())), 0);
        if (received > 0) {
            request.append(buffer, static_cast<size_t>(received));
            if (request.find("\r\n\r\n") != std::string::npos) {
                return true;
            }
        } else if (received == 0) {
            std::cerr << "native http incomplete request\n";
            return false;
        } else if (!HttpSocket::Retryable()) {
            std::cerr << "native http receive failed: " << HttpSocket::ErrorMessage() << "\n";
            return false;
        }
    }
    std::cerr << "native http request exceeds size limit\n";
    return false;
}

void SendResponse(HttpSocket::Handle fd, const char *response, size_t size,
                  const PosixHttpServerState &state, Clock::time_point deadline)
{
    size_t offset = 0;
    while (offset < size && WaitForClient(fd, POLLOUT, state, deadline)) {
#ifdef MSG_NOSIGNAL
        constexpr int flags = MSG_NOSIGNAL;
#else
        constexpr int flags = 0;
#endif
        const auto sent =
            send(fd, response + offset,
                 static_cast<int>(
                     std::min(size - offset, static_cast<size_t>(std::numeric_limits<int>::max()))),
                 flags);
        if (sent > 0) {
            offset += static_cast<size_t>(sent);
        } else if (sent == 0 || !HttpSocket::Retryable()) {
            std::cerr << "native http send failed: " << HttpSocket::ErrorMessage() << "\n";
            return;
        }
    }
}

}  // namespace

void StopHttpServer(PosixHttpServerState &serverState)
{
    serverState.mStopRequested.store(true, std::memory_order_relaxed);
}

void RunHttpServer(EarTunerControlState &controlState, PosixHttpServerState &serverState)
{
    if (serverState.mStopRequested.load(std::memory_order_relaxed)) {
        return;
    }
    if (serverState.mRequireAuthentication && !ValidControlToken(serverState.mToken)) {
        std::cerr << "native http requires valid control credentials\n";
        return;
    }
    HttpSocket::Runtime runtime;
    if (runtime.Error() != 0) {
        std::cerr << "native http initialization failed: " << runtime.Error() << "\n";
        return;
    }
    const bool unixSocket = !serverState.mSocketPath.empty();
#ifdef _WIN32
    if (unixSocket) {
        std::cerr << "native control Unix sockets are not supported on Windows\n";
        return;
    }
#endif
    if (unixSocket && !serverState.mRequireAuthentication) {
        std::cerr << "native control Unix sockets require authentication\n";
        return;
    }
    sockaddr_storage address{};
    int addressLength = 0;
#ifndef _WIN32
    struct stat socketInfo{};
    if (unixSocket) {
        const auto separator = serverState.mSocketPath.find_last_of('/');
        struct stat directoryInfo{};
        const auto directory = serverState.mSocketPath.substr(0, separator);
        if (separator == std::string::npos || separator == 0 ||
            lstat(directory.c_str(), &directoryInfo) != 0 || !S_ISDIR(directoryInfo.st_mode) ||
            directoryInfo.st_uid != geteuid() || (directoryInfo.st_mode & 0777) != 0700) {
            std::cerr << "native control socket requires a private user-owned directory\n";
            return;
        }
        auto *unixAddress = reinterpret_cast<sockaddr_un *>(&address);
        if (serverState.mSocketPath.size() >= sizeof(unixAddress->sun_path)) {
            std::cerr << "native control socket path is too long\n";
            return;
        }
        unixAddress->sun_family = AF_UNIX;
        std::memcpy(unixAddress->sun_path, serverState.mSocketPath.c_str(),
                    serverState.mSocketPath.size() + 1);
        addressLength = sizeof(*unixAddress);
        struct stat oldSocket{};
        if (lstat(unixAddress->sun_path, &oldSocket) == 0) {
            if (!S_ISSOCK(oldSocket.st_mode) || oldSocket.st_uid != geteuid()) {
                std::cerr << "native control socket path is not a user-owned socket\n";
                return;
            }
            const int probe = socket(AF_UNIX, SOCK_STREAM, 0);
            if (probe < 0) {
                std::cerr << "native control socket probe failed: " << std::strerror(errno) << "\n";
                return;
            }
            const int connected =
                connect(probe, reinterpret_cast<sockaddr *>(unixAddress), sizeof(*unixAddress));
            const int connectError = errno;
            close(probe);
            if (connected == 0 || connectError != ECONNREFUSED ||
                unlink(unixAddress->sun_path) != 0) {
                std::cerr << "native control socket is already in use or cannot be removed\n";
                return;
            }
        } else if (errno != ENOENT) {
            std::cerr << "native control socket inspection failed: " << std::strerror(errno)
                      << "\n";
            return;
        }
    } else
#endif
    {
        auto *tcpAddress = reinterpret_cast<sockaddr_in *>(&address);
        tcpAddress->sin_family = AF_INET;
        tcpAddress->sin_addr.s_addr = htonl(INADDR_LOOPBACK);
        tcpAddress->sin_port = htons(serverState.mPort);
        addressLength = sizeof(*tcpAddress);
    }
    const auto serverFd = socket(unixSocket ? AF_UNIX : AF_INET, SOCK_STREAM, 0);
    if (serverFd == HttpSocket::kInvalid) {
        std::cerr << "native http socket failed: " << HttpSocket::ErrorMessage() << "\n";
        return;
    }
    if (!unixSocket) {
        int reuseAddress = 1;
#ifdef _WIN32
        constexpr int reuseOption = SO_EXCLUSIVEADDRUSE;
#else
        constexpr int reuseOption = SO_REUSEADDR;
#endif
        if (setsockopt(serverFd, SOL_SOCKET, reuseOption,
                       reinterpret_cast<const char *>(&reuseAddress), sizeof(reuseAddress)) != 0) {
            std::cerr << "native http address option failed: " << HttpSocket::ErrorMessage()
                      << "\n";
            HttpSocket::Close(serverFd);
            return;
        }
    }

    if (!MakeNonblocking(serverFd) ||
        bind(serverFd, reinterpret_cast<sockaddr *>(&address), addressLength) < 0 ||
        listen(serverFd, 5) < 0) {
        std::cerr << "native http setup failed: " << HttpSocket::ErrorMessage() << "\n";
        HttpSocket::Close(serverFd);
        serverState.mServerFd.store(HttpSocket::kInvalid, std::memory_order_relaxed);
        return;
    }
#ifndef _WIN32
    if (unixSocket && lstat(serverState.mSocketPath.c_str(), &socketInfo) != 0) {
        std::cerr << "native control socket inspection failed: " << std::strerror(errno) << "\n";
        HttpSocket::Close(serverFd);
        return;
    }
#endif
    serverState.mServerFd.store(serverFd, std::memory_order_relaxed);

    if (unixSocket) {
        std::cout << "native control EarTunerUnixControlV1: listening on "
                  << serverState.mSocketPath << std::endl;
    } else {
        std::cout << "native http: listening on 127.0.0.1:" << serverState.mPort << std::endl;
    }
    constexpr char kOkResponse[] =
        "HTTP/1.1 200 OK\r\nContent-Length: 2\r\n"
        "X-Ear-Tuner-API-Version: 1\r\n"
        "X-Ear-Tuner-Auth: bearer\r\n\r\nOK";
    constexpr char kBadResponse[] =
        "HTTP/1.1 400 Bad Request\r\nContent-Length: 11\r\n"
        "X-Ear-Tuner-API-Version: 1\r\n"
        "\r\nBad Request";
    constexpr char kUnauthorizedResponse[] =
        "HTTP/1.1 401 Unauthorized\r\nContent-Length: 12\r\n"
        "WWW-Authenticate: Bearer realm=\"ear-tuner\"\r\n\r\nUnauthorized";

    while (!serverState.mStopRequested.load(std::memory_order_relaxed)) {
        HttpSocket::PollDescriptor listener{serverFd, POLLIN, 0};
        const int ready = HttpSocket::Poll(&listener, kStopPollMilliseconds);
        if (ready == 0 || (ready < 0 && HttpSocket::Retryable())) {
            continue;
        }
        if (ready < 0 || !(listener.revents & POLLIN)) {
            std::cerr << "native http listener poll failed\n";
            break;
        }
        const auto clientFd = accept(serverFd, nullptr, nullptr);
        if (clientFd == HttpSocket::kInvalid) {
            if (HttpSocket::Retryable()) {
                continue;
            }
            std::cerr << "native http accept failed: " << HttpSocket::ErrorMessage() << "\n";
            break;
        }
        if (!MakeNonblocking(clientFd)) {
            HttpSocket::Close(clientFd);
            continue;
        }
#ifdef SO_NOSIGPIPE
        int noSigpipe = 1;
        if (setsockopt(clientFd, SOL_SOCKET, SO_NOSIGPIPE, &noSigpipe, sizeof(noSigpipe)) < 0) {
            std::cerr << "native http SIGPIPE setup failed: " << std::strerror(errno) << "\n";
            HttpSocket::Close(clientFd);
            continue;
        }
#endif

        const auto deadline = Clock::now() + kClientTimeout;
        std::string request;
        bool valid = false;
        std::string dynamicResponse;
        if (ReadRequest(clientFd, serverState, deadline, request)) {
            if (serverState.mRequireAuthentication && !Authenticated(request, serverState.mToken)) {
                SendResponse(clientFd, kUnauthorizedResponse, sizeof(kUnauthorizedResponse) - 1,
                             serverState, deadline);
                HttpSocket::Close(clientFd);
                continue;
            }
            std::string query;
            if (IsDiagnosticsRequest(request) && serverState.mDiagnostics) {
                dynamicResponse = DiagnosticsResponse(serverState.mDiagnostics());
                valid = true;
            } else if (ParseControlQuery(request, query) && ValidControlParameters(query)) {
                double leftDb = 0.0;
                double rightDb = 0.0;
                double focusEnabled = 0.0;
                double focusBypass = 0.0;
                double outputGain = 0.0;
                double leftMode = 0.0;
                double rightMode = 0.0;
                double leftLevel = 0.0;
                double rightLevel = 0.0;
                const bool hasGains =
                    ParseParam(query, "left", leftDb) && ParseParam(query, "right", rightDb);
                const bool hasFocusEnabled = ParseParam(query, "focus_enabled", focusEnabled);
                const bool hasFocusBypass = ParseParam(query, "focus_bypass", focusBypass);
                const bool hasOutputGain = ParseParam(query, "output_gain", outputGain);
                const bool hasFocus = ParseFocus(query, "left", leftMode, leftLevel) &&
                                      ParseFocus(query, "right", rightMode, rightLevel);
                const bool hasTuning = UpdateDspTuning(controlState, query);
                valid = hasGains || hasFocusEnabled || hasFocusBypass || hasOutputGain ||
                        hasFocus || hasTuning;
                if (hasFocusEnabled) {
                    const bool enabled = focusEnabled != 0.0;
                    controlState.mFocusEnabled.store(enabled, std::memory_order_relaxed);
                    if (!enabled) {
                        controlState.mFocusBypassed.store(false, std::memory_order_relaxed);
                    }
                }
                if (hasFocusBypass) {
                    controlState.mFocusBypassed.store(
                        ActiveWithEarTuner(
                            controlState.mFocusEnabled.load(std::memory_order_relaxed),
                            focusBypass != 0.0),
                        std::memory_order_relaxed);
                }
                if (hasOutputGain) {
                    controlState.mOutputGain.store(
                        static_cast<float>(std::clamp(outputGain, 0.0, 1.5)),
                        std::memory_order_relaxed);
                }
                if (hasFocus) {
                    controlState.mLeftFocusMode.store(
                        static_cast<uint8_t>(std::clamp(leftMode, 0.0, 4.0)),
                        std::memory_order_relaxed);
                    controlState.mRightFocusMode.store(
                        static_cast<uint8_t>(std::clamp(rightMode, 0.0, 4.0)),
                        std::memory_order_relaxed);
                    controlState.mLeftFocusLevel.store(
                        static_cast<uint8_t>(std::clamp(leftLevel, 1.0, 3.0)),
                        std::memory_order_relaxed);
                    controlState.mRightFocusLevel.store(
                        static_cast<uint8_t>(std::clamp(rightLevel, 1.0, 3.0)),
                        std::memory_order_relaxed);
                }
            }
        }

        const char *response =
            dynamicResponse.empty() ? (valid ? kOkResponse : kBadResponse) : dynamicResponse.data();
        const size_t responseSize =
            dynamicResponse.empty() ? (valid ? sizeof(kOkResponse) - 1 : sizeof(kBadResponse) - 1)
                                    : dynamicResponse.size();
        SendResponse(clientFd, response, responseSize, serverState, deadline);
        HttpSocket::Close(clientFd);
    }
    serverState.mServerFd.store(HttpSocket::kInvalid, std::memory_order_relaxed);
    HttpSocket::Close(serverFd);
#ifndef _WIN32
    struct stat currentSocket{};
    if (unixSocket && lstat(serverState.mSocketPath.c_str(), &currentSocket) == 0 &&
        currentSocket.st_dev == socketInfo.st_dev && currentSocket.st_ino == socketInfo.st_ino &&
        unlink(serverState.mSocketPath.c_str()) != 0) {
        std::cerr << "native control socket cleanup failed: " << std::strerror(errno) << "\n";
    }
#endif
}