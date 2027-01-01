"""Mini Redis 실행 파일: 입력받기, 실행하기, 출력하기를 반복한다."""

from mini_redis.commands import execute
from mini_redis.parser import parse_line
from mini_redis.store import Store

PROMPT = "mini-redis> "


def main():
    """exit 또는 quit을 입력할 때까지 명령을 반복해서 받는다."""
    store = Store()
    while True:
        try:
            line = input(PROMPT)
            line.encode("utf-8")  # 저장할 수 없는 깨진 글자가 있는지 확인한다.
        except (EOFError, KeyboardInterrupt):
            # Ctrl+D나 Ctrl+C를 눌러도 오류 화면 없이 끝낸다.
            print()
            break
        except UnicodeError:
            # 깨진 글자가 들어와도 저장한 데이터를 잃지 않도록 계속한다.
            print("(error) ERR invalid UTF-8 input")
            continue

        try:
            pieces = parse_line(line)
        except ValueError as error:
            print(f"(error) ERR {error}")
            continue

        if not pieces:
            continue  # 아무것도 입력하지 않으면 다시 묻는다.

        if pieces[0].upper() in ("EXIT", "QUIT"):
            break

        print(execute(store, pieces))


if __name__ == "__main__":
    main()
