def get_client_ip(request) -> str:
    """
    Extract the client IP address from request headers.

    Args:
        request: Django HttpRequest object.

    Returns:
        str: Client IP address as a string.
    """
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        # Might be a comma-separated list of IPs
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")
