"""Send sample ESP32 readings to a running backend for a local demonstration."""

import argparse
import json
import time
from urllib.request import Request, urlopen


def main() -> None:
    parser = argparse.ArgumentParser(description="Simula lecturas de un ESP32")
    parser.add_argument("--url", default="http://localhost:8000/sensor-data")
    parser.add_argument("--device-id", default="esp32_demo")
    parser.add_argument("--count", type=int, default=0, help="0 = enviar hasta Ctrl+C")
    parser.add_argument("--interval", type=float, default=10.0)
    args = parser.parse_args()
    if args.count < 0 or args.interval < 0:
        parser.error("count e interval deben ser no negativos")

    index = 0
    try:
        while args.count == 0 or index < args.count:
            payload = {
                "deviceId": args.device_id,
                "temperatura": round(23.0 + (index % 8) * 0.35, 2),
                "humedad": round(58.0 - (index % 6) * 0.6, 2),
                "nivelAgua": max(0, 4 - index // 4 % 5),
            }
            request = Request(
                args.url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=10) as response:
                print(response.status, payload, flush=True)
            index += 1
            if args.count == 0 or index < args.count:
                time.sleep(args.interval)
    except KeyboardInterrupt:
        print("Simulación detenida")


if __name__ == "__main__":
    main()
