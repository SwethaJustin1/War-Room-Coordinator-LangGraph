"""
Mock status data for one incident scenario (checkout-service).

Mirrors tools/get-system-status.ts from the ADK version of War Room
Coordinator, so both ports produce comparable output for the same
incident. Embedded as a Python constant (same reasoning as the ADK
repo: keep it independent of file-path lookups / working directory).
"""

SYSTEM_STATUS = {
    "network": (
        "The network status for checkout-service is healthy. Load "
        "balancers report normal latency averaging 12ms with no "
        "packet loss detected across the subnet."
    ),
    "database": (
        "The database status is degraded. Primary checkout database "
        "replica lag is at 8.2 seconds, well above the 2.0-second "
        "threshold, with connection pool utilization at 92%."
    ),
    "app": (
        "The app tier for checkout-service is currently down. Only 2 "
        "of 6 pods are healthy, with 4 pods failing in a restart loop "
        "due to repeated 502 errors from the payment-processor "
        "sidecar."
    ),
}


def get_system_status(domain: str) -> str:
    """Return mock raw status data for a given domain: network | database | app."""
    return SYSTEM_STATUS[domain]
