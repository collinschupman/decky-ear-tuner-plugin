#pragma once

#include <cmath>
#include <cstdlib>
#include <string>

/**
 * Extracts a control query from a supported HTTP GET request line.
 *
 * Accepts `/api/v1/control?` and the legacy `/?` path, requiring a non-empty
 * query followed by a space (the start of the HTTP version).
 *
 * @param request HTTP request line.
 * @param query Receives the query substring on success; unchanged on failure.
 * @return True when a supported request target and query are found.
 */
inline bool ParseControlQuery(const std::string &request, std::string &query)
{
    constexpr char kRequestPrefix[] = "GET ";
    constexpr char kVersionedPath[] = "/api/v1/control?";
    constexpr char kLegacyPath[] = "/?";

    if (request.compare(0, sizeof(kRequestPrefix) - 1, kRequestPrefix) != 0) {
        return false;
    }

    const size_t targetStart = sizeof(kRequestPrefix) - 1;
    size_t queryStart = std::string::npos;
    if (request.compare(targetStart, sizeof(kVersionedPath) - 1, kVersionedPath) == 0) {
        queryStart = targetStart + sizeof(kVersionedPath) - 1;
    } else if (request.compare(targetStart, sizeof(kLegacyPath) - 1, kLegacyPath) == 0) {
        queryStart = targetStart + sizeof(kLegacyPath) - 1;
    } else {
        return false;
    }

    const size_t queryEnd = request.find(' ', queryStart);
    if (queryEnd == std::string::npos || queryEnd == queryStart) {
        return false;
    }
    query = request.substr(queryStart, queryEnd - queryStart);
    return true;
}

/**
 * Parses a numeric value for a named key from a query string.
 *
 * Finds the first matching query parameter and parses its complete finite value.
 *
 * @param query Query string to search.
 * @param key Parameter name without an equals sign.
 * @param output Receives the parsed value on success; unchanged on failure.
 * @return True if the key is found and its complete value is finite.
 */
inline bool ParseParam(const std::string &query, const std::string &key, double &output)
{
    const std::string keyPrefix = key + "=";
    auto pos = query.find(keyPrefix);
    while (pos != std::string::npos && pos != 0 && query[pos - 1] != '&') {
        pos = query.find(keyPrefix, pos + 1);
    }
    if (pos == std::string::npos) {
        return false;
    }
    pos += keyPrefix.size();
    char *end = nullptr;
    const char *start = query.c_str() + pos;
    const double value = std::strtod(start, &end);
    if (start == end || (*end != '\0' && *end != '&') || !std::isfinite(value)) {
        return false;
    }
    output = value;
    return true;
}

/** Reject malformed control queries before applying any parameters. */
inline bool ValidControlParameters(const std::string &query)
{
    size_t start = 0;
    while (start < query.size()) {
        const auto end = query.find('&', start);
        const auto equals = query.find('=', start);
        if (equals == std::string::npos || equals == start ||
            (end != std::string::npos && equals >= end)) {
            return false;
        }
        char *parsedEnd = nullptr;
        const char *valueStart = query.c_str() + equals + 1;
        const double value = std::strtod(valueStart, &parsedEnd);
        const char *parameterEnd = query.c_str() + (end == std::string::npos ? query.size() : end);
        if (valueStart == parsedEnd || parsedEnd != parameterEnd || !std::isfinite(value)) {
            return false;
        }
        if (end == std::string::npos) {
            return true;
        }
        start = end + 1;
    }
    return false;
}
