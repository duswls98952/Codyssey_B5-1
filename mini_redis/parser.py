"""사용자가 입력한 한 줄을 명령, 키, 값 조각으로 나눈다."""


def parse_line(line):
    """입력 한 줄을 공백 기준으로 나눠 조각 목록으로 돌려준다.

    큰따옴표로 시작한 조각은 닫는 따옴표까지를 한 조각으로 보고,
    감싼 따옴표는 뺀다. 따옴표가 올바르게 닫히지 않으면 ValueError를 낸다.
    """
    pieces = []
    i = 0
    while i < len(line):
        # 조각 사이의 공백은 건너뛴다.
        if line[i].isspace():
            i += 1
            continue

        if line[i] == '"':
            # 따옴표 조각: 닫는 따옴표를 찾아 그 사이만 담는다.
            end = line.find('"', i + 1)
            if end == -1:
                raise ValueError("unbalanced quotes")
            pieces.append(line[i + 1:end])
            i = end + 1
            # "Bob"x 처럼 닫는 따옴표 뒤에 글자가 바로 붙으면 잘못된 입력이다.
            if i < len(line) and not line[i].isspace():
                raise ValueError("unbalanced quotes")
        else:
            # 일반 조각: 다음 공백이 나올 때까지 담는다.
            start = i
            while i < len(line) and not line[i].isspace():
                i += 1
            pieces.append(line[start:i])
    return pieces
