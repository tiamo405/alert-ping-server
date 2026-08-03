import logging
import os
import subprocess
import socket
import time
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def ping_server(host: str) -> tuple[bool, str]:
    command = ["ping", "-c", "1", "-W", "5", host]
    result = subprocess.run(command, capture_output=True, text=True)
    output = (result.stdout + result.stderr).strip()
    success = result.returncode == 0
    return success, output


def check_http(url: str) -> tuple[bool, str]:
    response = requests.get(url, timeout=10)
    details = f"HTTP {response.status_code} from {url}"
    return True, details


def check_tcp(host: str, port: int) -> tuple[bool, str]:
    with socket.create_connection((host, port), timeout=10):
        pass
    return True, f"TCP connect succeeded to {host}:{port}"


def build_http_url(host: str) -> str:
    configured_url = os.getenv("HTTP_URL", "").strip()
    if configured_url:
        return configured_url
    return f"http://{host}"


def get_tcp_port() -> int | None:
    raw_value = os.getenv("TCP_PORT", "").strip()
    if not raw_value:
        return None
    try:
        return int(raw_value)
    except ValueError as exc:
        raise RuntimeError("TCP_PORT must be an integer") from exc


def probe_with_fallbacks(host: str) -> tuple[bool, str]:
    icmp_success, icmp_details = ping_server(host)
    if icmp_success:
        return True, f"ICMP success\n{icmp_details}"

    fallback_details = [f"ICMP failed\n{icmp_details}"]

    http_url = build_http_url(host)
    if http_url:
        try:
            http_success, http_details = check_http(http_url)
            if http_success:
                return True, f"HTTP success after ICMP failed\n{http_details}"
        except Exception as exc:
            fallback_details.append(f"HTTP failed\n{exc}")

    tcp_port = get_tcp_port()
    if tcp_port is not None:
        try:
            tcp_success, tcp_details = check_tcp(host, tcp_port)
            if tcp_success:
                return True, f"TCP success after ICMP failed\n{tcp_details}"
        except Exception as exc:
            fallback_details.append(f"TCP failed\n{exc}")

    return False, "\n\n".join(fallback_details)


def send_telegram_message(token: str, chat_id: str, message: str) -> None:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    response = requests.post(
        url,
        json={"chat_id": chat_id, "text": message},
        timeout=15,
    )
    response.raise_for_status()


def format_message(host: str, success: bool, details: str) -> str:
    title_icon = "✅" if success else "❌❌❌❌❌❌"
    status_text = "PASS" if success else "FAIL"
    timestamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    details_block = f"\nDetails:\n{details}" if details else ""
    return (
        f"{title_icon} PING REPORT\n"
        f"Server: {host}\n"
        f"Status: {status_text}\n"
        f"Time: {timestamp}\n"
        f"{details_block}"
    )


def run_once() -> None:
    host = require_env("IP_SERVER")
    token = require_env("KEY_TELE")
    channel_chat_id = os.getenv("CHANNEL_CHAT_ID", "").strip() or require_env("ID_USER")

    success, details = probe_with_fallbacks(host)
    message = format_message(host, success, details)

    logging.info("Ping result for %s: %s", host, "up" if success else "down")
    if not success:
        print(message)
    send_telegram_message(token, channel_chat_id, message)


def main() -> None:
    interval_seconds = int(os.getenv("PING_INTERVAL_SECONDS", "3600"))

    while True:
        try:
            run_once()
        except Exception as exc:
            logging.exception("Ping cycle failed: %s", exc)

        time.sleep(interval_seconds)


if __name__ == "__main__":
    main()