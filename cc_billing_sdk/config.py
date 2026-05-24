from dataclasses import dataclass, field


@dataclass
class BUMConfig:
    base_url: str
    timeout_seconds: float = 10.0
    connect_timeout_seconds: float = 5.0
