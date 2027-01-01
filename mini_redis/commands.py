"""명령 실행: 입력 조각을 확인하고 저장소를 불러 결과 문장을 만든다."""

MAX_INTEGER = 2 ** 63 - 1

NOT_INTEGER = "(error) ERR value is not an integer or out of range"
OUT_OF_MEMORY = "(error) OOM command not allowed when used_memory > 'maxmemory'"


def execute(store, pieces):
    """조각 목록을 명령으로 실행하고 화면에 보여 줄 문장을 돌려준다."""
    name = pieces[0]
    args = pieces[1:]
    command = name.upper()

    store.remove_expired()  # 어떤 명령이든 만료된 키부터 치운다.

    if command == "SET":
        if len(args) != 2:
            return _wrong_arguments(name)
        return "OK" if store.set(args[0], args[1]) else OUT_OF_MEMORY

    if command == "GET":
        if len(args) != 1:
            return _wrong_arguments(name)
        value = store.get(args[0])
        return "(nil)" if value is None else f'"{value}"'

    if command == "DEL":
        if len(args) != 1:
            return _wrong_arguments(name)
        return _integer(1 if store.delete(args[0]) else 0)

    if command == "EXISTS":
        if len(args) != 1:
            return _wrong_arguments(name)
        return _integer(1 if store.exists(args[0]) else 0)

    if command == "DBSIZE":
        if args:
            return _wrong_arguments(name)
        return _integer(store.size())

    if command == "KEYS":
        if args:
            return _wrong_arguments(name)
        return _numbered_list(store.keys())

    if command == "EXPIRE":
        if len(args) != 2:
            return _wrong_arguments(name)
        seconds = _parse_integer(args[1])
        if seconds is None:
            return NOT_INTEGER
        return _integer(1 if store.expire(args[0], seconds) else 0)

    if command == "TTL":
        if len(args) != 1:
            return _wrong_arguments(name)
        return _integer(store.ttl(args[0]))

    if command == "CONFIG":
        if len(args) != 3:
            return _wrong_arguments(name)
        if args[0].upper() == "SET" and args[1].lower() == "maxmemory":
            return _set_max_memory(store, args[2])
        return _unknown_command(f"{name} {args[0]} {args[1]}")

    if command == "INFO":
        if len(args) != 1:
            return _wrong_arguments(name)
        if args[0].lower() == "memory":
            return _memory_info(store)
        return _unknown_command(f"{name} {args[0]}")

    return _unknown_command(name)


def _set_max_memory(store, text):
    """메모리 한도를 바꾼다. 이미 넘어서 키를 지웠으면 경고를 덧붙인다."""
    limit = _parse_integer(text)
    if limit is None or limit < 0:
        return NOT_INTEGER
    used = store.used_memory
    evicted = store.set_max_memory(limit)
    if evicted == 0:
        return "OK"
    return (
        f"OK\n(warning) maxmemory {limit} < used_memory {used}, "
        f"evicted {evicted} key(s)"
    )


def _memory_info(store):
    """메모리 사용량, 한도, 한도를 넘어 지운 키 개수를 보여 준다."""
    return (
        f"used_memory:{store.used_memory}\n"
        f"maxmemory:{store.max_memory}\n"
        f"evicted_keys:{store.evicted_keys}"
    )


def _integer(number):
    """정수 결과를 Redis 모양으로 만든다."""
    return f"(integer) {number}"


def _numbered_list(keys):
    """키 목록을 한 줄에 하나씩 번호를 붙여 보여 준다."""
    if not keys:
        return "(empty array)"
    lines = []
    for number, key in enumerate(keys, start=1):
        lines.append(f'{number}. "{key}"')
    return "\n".join(lines)


def _unknown_command(name):
    """없는 명령 오류 문장을 만든다."""
    return f"(error) ERR unknown command '{name}'"


def _wrong_arguments(name):
    """인자 개수 오류 문장을 만든다."""
    return f"(error) ERR wrong number of arguments for '{name}' command"


def _parse_integer(text):
    """글자를 정수로 바꾼다. 정수가 아니거나 범위를 벗어나면 None."""
    digits = text[1:] if text.startswith("-") else text
    if not (digits.isascii() and digits.isdigit()):
        return None
    # 19자리를 넘으면 어차피 범위 밖이라 숫자로 바꾸지 않는다.
    if len(digits.lstrip("0")) > 19:
        return None
    number = int(text)
    if abs(number) > MAX_INTEGER:
        return None
    return number
