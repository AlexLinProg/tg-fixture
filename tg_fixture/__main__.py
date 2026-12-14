import argparse
import os

from .server import make_server


def main():
    parser = argparse.ArgumentParser(prog="tg_fixture", description="локальная заглушка Telegram Bot API")
    parser.add_argument("--host", default=os.getenv("TG_FIXTURE_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("TG_FIXTURE_PORT", "8081")))
    args = parser.parse_args()
    server = make_server(args.host, args.port)
    print(f"tg-fixture слушает http://{args.host}:{args.port}, бот ходит на /bot<любой токен>/<метод>", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
