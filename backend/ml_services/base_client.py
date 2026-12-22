# backend/ml_services/base_client.py
import logging
from typing import Any, Dict, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from shared.exceptions import InfrastructureError

logger = logging.getLogger(__name__)


class BaseMLHttpClient:
    """Cliente HTTP base con reutilización de conexiones y control de timeouts."""

    def __init__(self, endpoint_url: str, default_timeout: int = 10, max_retries: int = 1):
        self.endpoint_url = endpoint_url
        self.default_timeout = default_timeout
        self.session = requests.Session()

        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=0.3,
            status_forcelist=[502, 503, 504],
            allowed_methods=["POST"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def post_json(self, payload: Dict[str, Any], timeout: Optional[int] = None) -> Any:
        effective_timeout = timeout or self.default_timeout
        try:
            response = self.session.post(
                self.endpoint_url,
                json=payload,
                timeout=effective_timeout,
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout as exc:
            logger.warning("Timeout (%ss) llamando a %s", effective_timeout, self.endpoint_url)
            raise InfrastructureError(f"Timeout en servicio ML ({self.endpoint_url})") from exc
        except requests.exceptions.RequestException as exc:
            logger.warning("Error HTTP llamando a %s: %s", self.endpoint_url, str(exc))
            raise InfrastructureError(f"Falla de comunicación con servicio ML: {str(exc)}") from exc