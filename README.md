# Mini Redis

터미널에서 쓰는 작은 키-값 저장소입니다. Python의 `dict`, `set`, `collections`를 쓰지 않고 해시맵, 이중 연결 리스트, 최소 힙을 직접 구현했습니다.

- 키로 값을 저장하고 찾습니다.
- 메모리 한도를 넘으면 가장 오래 쓰지 않은 키부터 지웁니다(LRU).
- 키마다 유효 시간을 걸 수 있습니다(TTL).

데이터는 메모리에만 있으므로 프로그램을 끝내면 사라집니다.

## 실행 방법

Python 3.8 이상이 필요하고, 따로 설치할 패키지는 없습니다.

```bash
python3 main.py
```

`exit`나 `quit`을 입력하면 끝납니다.

## 실행 예시

```text
mini-redis> CONFIG SET maxmemory 30
OK
mini-redis> SET user:1 "Alice"
OK
mini-redis> SET user:2 "Bob"
OK
mini-redis> SET user:3 "Charlie"
OK
mini-redis> GET user:1
(nil)
mini-redis> INFO memory
used_memory:22
maxmemory:30
evicted_keys:1
```

`user:3`을 저장하면 사용량이 33바이트가 되어 한도를 넘습니다. 그래서 가장 오래 쓰지 않은 `user:1`이 지워집니다.

## 명령어

| 명령 | 하는 일 | 결과 |
|---|---|---|
| `SET key value` | 저장하거나 덮어쓴다. 기존 만료 시간은 없어진다 | `OK` |
| `GET key` | 값을 읽는다 | `"value"`, 없으면 `(nil)` |
| `DEL key` | 지운다 | 지웠으면 `(integer) 1`, 없으면 `0` |
| `EXISTS key` | 있는지 확인한다 | 있으면 `(integer) 1`, 없으면 `0` |
| `DBSIZE` | 키 개수를 센다 | `(integer) N` |
| `KEYS` | 모든 키를 보여 준다. 순서는 정해져 있지 않다 | 번호 목록, 없으면 `(empty array)` |
| `EXPIRE key seconds` | 만료 시간을 건다. 0 이하면 바로 지운다 | 키가 있으면 `(integer) 1`, 없으면 `0` |
| `TTL key` | 남은 초를 올림해서 보여 준다 | 남은 초, 만료가 없으면 `-1`, 키가 없으면 `-2` |
| `CONFIG SET maxmemory bytes` | 메모리 한도를 정한다. 0은 무제한이다 | `OK` |
| `INFO memory` | 사용량, 한도, 한도를 넘어 지운 키 개수를 보여 준다 | 세 줄 |

- 명령은 대소문자를 구분하지 않고, 키와 값은 구분합니다.
- 공백이 있는 값은 `"hello world"`처럼 큰따옴표로 감쌉니다.

### 오류

| 상황 | 출력 |
|---|---|
| 없는 명령 | `(error) ERR unknown command 'HELLO'` |
| 인자 개수가 다름 | `(error) ERR wrong number of arguments for 'GET' command` |
| 정수가 아니거나 범위를 벗어남 | `(error) ERR value is not an integer or out of range` |
| 키와 값만으로 한도를 넘음 | `(error) OOM command not allowed when used_memory > 'maxmemory'` |
| 따옴표를 닫지 않음 | `(error) ERR unbalanced quotes` |
| 깨진 글자 입력 | `(error) ERR invalid UTF-8 input` |

## 구조

```text
├── main.py              입력과 출력을 반복한다
└── mini_redis/
    ├── parser.py        입력 한 줄을 명령, 키, 값으로 나눈다
    ├── commands.py      명령을 확인하고 결과 문장을 만든다
    ├── store.py         자료구조 3개를 묶어 값, 만료, 메모리를 관리한다
    ├── hash_map.py      체이닝 해시맵
    ├── linked_list.py   이중 연결 리스트
    └── min_heap.py      최소 힙
```

| 자료구조 | 맡은 일 |
|---|---|
| 해시맵 | 키로 값과 만료 시각을 찾는다 |
| 이중 연결 리스트 | 키를 사용한 순서대로 둔다. 해시맵의 칸마다 충돌한 키를 잇는 데도 쓴다 |
| 최소 힙 | 가장 먼저 만료될 키를 알려 준다 |

## 동작 방식

### 해시맵

키의 UTF-8 바이트마다 `h = h * 31 + 바이트`를 계산하고, 칸 수로 나눈 나머지를 칸 번호로 씁니다. 같은 칸에 온 키는 이중 연결 리스트로 잇습니다.

칸은 8개로 시작합니다. 키 수가 칸 수의 75%를 넘으면 칸을 2배로 늘리고 모든 키의 칸 번호를 다시 계산합니다.

### GET

1. 시간이 지난 키를 지웁니다.
2. 해시맵에서 키를 찾습니다. 없으면 `(nil)`을 돌려주고 끝냅니다.
3. 키를 사용 순서의 맨 앞으로 옮기고 값을 돌려줍니다.

해시맵에 그 키의 리스트 노드도 함께 저장하므로, 리스트를 뒤지지 않고 바로 옮깁니다.

### SET과 메모리 한도

사용량은 `키의 UTF-8 바이트 수 + 값의 UTF-8 바이트 수`를 모두 더한 값입니다.

1. 키와 값만으로 한도를 넘으면 OOM 오류를 냅니다. 기존 데이터는 바꾸지 않습니다.
2. 저장하고 사용 순서의 맨 앞에 둡니다.
3. 사용량이 한도 이하가 될 때까지 맨 뒤의 키부터 지우고 `evicted_keys`를 늘립니다.

한도를 현재 사용량보다 낮추면 바로 지우고, 지운 개수를 경고로 알려 줍니다.

### 만료

만료 시각은 해시맵에 저장하고, 같은 기록을 힙에도 넣습니다. 명령을 실행할 때마다 힙의 맨 위부터 시간이 지난 기록을 꺼냅니다.

꺼낸 시각이 해시맵의 시각과 같으면 키를 지우고, 다르면 만료를 바꾸기 전의 옛 기록이므로 버립니다. 힙 가운데에 있는 기록을 찾아 지우지 않아도 되는 대신, 옛 기록이 맨 위로 올 때까지 힙에 남습니다.

## 실행 화면

평가 항목별 코드 위치와 설명은 [평가 증빙 모음](docs/evaluation-evidence.md)에 있습니다.

### 기본 명령

![기본 명령 6개 실행 결과](docs/screenshots/04-string-commands.png)

### 만료

![EXPIRE와 TTL 실행 결과](docs/screenshots/03-ttl.png)

### 메모리 한도와 LRU

![한도를 넘어 오래된 키가 지워지는 결과](docs/screenshots/05-lru-eviction.png)

### 오류

![오류 출력 결과](docs/screenshots/05-errors.png)

### 해시맵 충돌과 확장

내부 상태를 출력하는 시험 코드로 확인한 결과입니다. 7번째 키를 넣을 때 칸이 8개에서 16개로 늘어납니다.

![해시맵 충돌과 2배 확장 결과](docs/screenshots/02-hash-map-resize.png)
