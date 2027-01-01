# 평가 증빙 모음

평가 항목 순서대로 코드와 캡처를 모았다. 번호는 `항목-문항` 순서다(예: 1-2는 항목 1의 두 번째 문항). 코드 이름을 누르면 해당 줄로 이동한다.

| 항목 | 바로 가기 |
|---|---|
| 1 | [1-1](#1-1) · [1-2](#1-2) · [1-3](#1-3) · [1-4](#1-4) · [1-5](#1-5) |
| 2 | [2-1](#2-1) · [2-2](#2-2) · [2-3](#2-3) · [2-4](#2-4) |
| 3 | [3-1](#3-1) · [3-2](#3-2) · [3-3](#3-3) · [3-4](#3-4) · [3-5](#3-5) |
| 4 | [4-1](#4-1) · [4-2](#4-2) · [4-3](#4-3) |

---

## 1-1

기본 명령 6개는 `execute`가 명령을 고르고 `Store`가 처리한다.

| 명령 | 명령 확인과 출력 | 저장소 처리 |
|---|---|---|
| `SET` | [`SET`](../mini_redis/commands.py#L17-L20) | [`set`](../mini_redis/store.py#L40-L62) |
| `GET` | [`GET`](../mini_redis/commands.py#L22-L26) | [`get`](../mini_redis/store.py#L64-L70) |
| `DEL` | [`DEL`](../mini_redis/commands.py#L28-L31) | [`delete`](../mini_redis/store.py#L72-L82) |
| `EXISTS` | [`EXISTS`](../mini_redis/commands.py#L33-L36) | [`exists`](../mini_redis/store.py#L84-L86) |
| `DBSIZE` | [`DBSIZE`](../mini_redis/commands.py#L38-L41) | [`size`](../mini_redis/store.py#L88-L90) |
| `KEYS` | [`KEYS`](../mini_redis/commands.py#L43-L46) | [`keys`](../mini_redis/store.py#L92-L94) |

![기본 명령 6개 실행 결과](screenshots/04-string-commands.png)

없는 키는 `EXISTS`와 `DEL`이 `0`, `GET`이 `(nil)`을 돌려준다. `user:2`를 지운 뒤에는 `KEYS`에서도 빠진다.

---

## 1-2

저장한 뒤 사용량이 한도를 넘으면 가장 오래 쓰지 않은 키부터 지운다.

| 코드 | 하는 일 |
|---|---|
| [`set`](../mini_redis/store.py#L40-L62) | 저장한 뒤 `_evict`를 부른다 |
| [`_evict`](../mini_redis/store.py#L132-L141) | 한도 이하가 될 때까지 맨 뒤의 키를 지운다 |

![한도를 넘어 오래된 키가 지워지는 결과](screenshots/05-lru-eviction.png)

- 한도 30에서 `user:3`을 저장하면 사용량이 33이 되어 `user:1`이 지워진다.
- `GET user:2`로 `user:2`를 사용한 뒤 `user:4`를 저장하면, `user:2` 대신 `user:3`이 지워진다.

---

## 1-3

`INFO memory`는 사용량, 한도, 한도를 넘어 지운 키의 누적 개수를 보여 준다.

| 코드 | 하는 일 |
|---|---|
| [`_memory_info`](../mini_redis/commands.py#L93-L99) | 세 값을 출력한다 |
| [`_entry_size`](../mini_redis/store.py#L144-L146) | 키와 값의 UTF-8 바이트 수를 더한다 |
| [`_set_max_memory`](../mini_redis/commands.py#L78-L90) | 한도를 바꾸고, 키가 지워졌으면 경고를 붙인다 |

캡처는 [05-lru-eviction.png](screenshots/05-lru-eviction.png)다.
- `used_memory:22`는 `user:2`+`Bob`(9)과 `user:3`+`Charlie`(13)의 합이다.
- 한도를 15로 낮추면 키 하나가 바로 지워져 `used_memory:10`, `evicted_keys:3`이 된다.
- `DEL`이나 만료로 없어진 키는 `evicted_keys`에 세지 않는다.

---

## 1-4

| 코드 | 하는 일 |
|---|---|
| [`expire`](../mini_redis/store.py#L96-L105) | 만료 시각을 저장하고 힙에 넣는다. 0 이하면 바로 지운다 |
| [`ttl`](../mini_redis/store.py#L107-L115) | 남은 초를 올림한다. 만료가 없으면 `-1`, 키가 없으면 `-2` |
| [`remove_expired`](../mini_redis/store.py#L122-L130) | 시간이 지난 키를 지운다 |
| [`execute`](../mini_redis/commands.py#L15) | 명령을 실행하기 전마다 `remove_expired`를 부른다 |

![EXPIRE와 TTL 실행 결과](screenshots/03-ttl.png)

- 10초가 지나면 `GET`은 `(nil)`, `TTL`은 `-2`, `EXPIRE`는 `0`이다.
- 만료를 건 키를 `SET`으로 덮어쓰면 `TTL`이 `-1`로 돌아온다.

---

## 1-5

| 오류 | 코드 |
|---|---|
| 없는 명령 | [`_unknown_command`](../mini_redis/commands.py#L117-L119) |
| 인자 개수 | [`_wrong_arguments`](../mini_redis/commands.py#L122-L124) |
| 정수 | [`_parse_integer`](../mini_redis/commands.py#L127-L138), [`NOT_INTEGER`](../mini_redis/commands.py#L5) |
| OOM | [`set`](../mini_redis/store.py#L40-L62), [`OUT_OF_MEMORY`](../mini_redis/commands.py#L6) |

![오류 출력 결과](screenshots/05-errors.png)

한도 10에서 16바이트인 `SET a "123456789012345"`는 OOM으로 거절된다. 저장하기 전에 크기를 확인하므로 기존 값 `"1"`은 그대로다.

---

## 2-1

노드는 `prev`, `next`, `data`를 갖는다. 양 끝에 데이터가 없는 `head`와 `tail`을 두어서, 진짜 노드에는 앞뒤 노드가 항상 있다. 어느 메서드에도 반복문이 없고 연결 몇 개만 바꾸므로 O(1)이다.

| 코드 | 하는 일 |
|---|---|
| [`Node`](../mini_redis/linked_list.py#L4-L10) | 노드의 세 필드 |
| [`__init__`](../mini_redis/linked_list.py#L20-L24) | `head`와 `tail`을 잇는다 |
| [`_link_after`](../mini_redis/linked_list.py#L64-L70) | 노드 하나를 끼워 넣는다 |
| [`insert_front`](../mini_redis/linked_list.py#L26-L30), [`insert_back`](../mini_redis/linked_list.py#L32-L36) | 맨 앞, 맨 뒤에 넣는다 |
| [`remove_node`](../mini_redis/linked_list.py#L50-L57) | 앞뒤 노드를 서로 이어 가운데 노드를 뺀다 |
| [`remove_front`](../mini_redis/linked_list.py#L38-L42), [`remove_back`](../mini_redis/linked_list.py#L44-L48) | 맨 앞, 맨 뒤를 뺀다 |
| [`move_to_front`](../mini_redis/linked_list.py#L59-L62) | 빼서 `head` 뒤에 다시 잇는다 |

---

## 2-2

키(글자)를 받아 칸 번호를 만든다.

1. 키를 UTF-8 바이트로 바꾼다.
2. 바이트마다 `결과 * 31 + 바이트`를 계산하고, 2³²로 나눈 나머지만 남긴다.
3. 칸 수로 나눈 나머지가 칸 번호다.

예: `"ab"` → 97, 98 → 97 × 31 + 98 = 3105 → 칸이 8개면 1번 칸

| 코드 | 하는 일 |
|---|---|
| [`_hash`](../mini_redis/hash_map.py#L74-L79) | 1, 2번 |
| [`_bucket_of`](../mini_redis/hash_map.py#L81-L83) | 3번 |

31을 곱하므로 `ab`와 `ba`처럼 글자 순서만 다른 키도 해시값이 달라진다(3105, 3135).

---

## 2-3

칸마다 이중 연결 리스트를 하나씩 두고, 같은 칸에 온 키를 이어서 담는다. 직접 만든 리스트를 재사용했고, 찾은 노드를 `remove_node`로 바로 뺄 수 있다.

| 코드 | 하는 일 |
|---|---|
| [`Entry`](../mini_redis/hash_map.py#L11-L16) | 노드의 `data`에 담는 키와 값 |
| [`_make_buckets`](../mini_redis/hash_map.py#L105-L107) | 칸마다 리스트를 만든다 |
| [`_find_node`](../mini_redis/hash_map.py#L85-L93) | 칸 하나만 보며 키가 같은 노드를 찾는다 |
| [`put`](../mini_redis/hash_map.py#L29-L38) | 있는 키면 값만 바꾸고, 없으면 칸의 맨 뒤에 잇는다 |

![해시맵 충돌과 2배 확장 결과](screenshots/02-hash-map-resize.png)

`[충돌]`에서 `a`와 `ab`가 같은 1번 칸에 있지만, 키를 비교하므로 각각 `Bob`과 `Alice`를 찾는다.

---

## 2-4

| 코드 | 하는 일 |
|---|---|
| [`put`](../mini_redis/hash_map.py#L29-L38) | 새 키를 넣은 뒤 `키 수 / 칸 수`가 0.75를 넘는지 확인한다 |
| [`_resize`](../mini_redis/hash_map.py#L95-L103) | 칸을 2배로 늘리고 키를 옮긴다 |

1. 칸이 2배인 새 칸 묶음을 만든다.
2. 옛 칸에서 키를 하나씩 꺼낸다.
3. 새 칸 수로 칸 번호를 다시 계산해 넣는다.

캡처는 [02-hash-map-resize.png](screenshots/02-hash-map-resize.png)다. 키 6개(0.75)에서는 8칸 그대로이고, 7개(0.875)가 되면 16칸으로 늘어난다. `ba`는 해시값이 3135로 같지만 칸 수가 바뀌어 7번에서 15번 칸으로 옮겨진다.

---

## 3-1

| 구조 | 답하는 질문 | 혼자서 못 하는 일 |
|---|---|---|
| 해시맵 | 이 키는 어디 있나? | 사용한 순서를 모른다 |
| 이중 연결 리스트 | 누가 가장 오래 안 쓰였나? | 키를 찾으려면 처음부터 뒤져야 한다 |

둘은 `Record.lru_node`로 이어진다. 해시맵에서 찾은 `Record`에 그 키의 리스트 노드가 들어 있다.

| 코드 | 하는 일 |
|---|---|
| [`Record`](../mini_redis/store.py#L11-L17) | 값, 리스트 노드, 만료 시각을 묶는다 |
| [`__init__`](../mini_redis/store.py#L32-L38) | 해시맵, 리스트, 힙을 만든다 |

---

## 3-2

1. **조회:** 해시맵으로 `Record`를 찾는다. 평균 O(1)이다.
2. **갱신:** `Record`에 적힌 노드를 `move_to_front`로 옮긴다. O(1)이다.
3. **제거:** 맨 뒤 노드를 `remove_back`으로 뺀다. O(1)이다.

| 코드 | 하는 일 |
|---|---|
| [`get`](../mini_redis/store.py#L64-L70) | 1, 2번 |
| [`move_to_front`](../mini_redis/linked_list.py#L59-L62) | 2번 |
| [`remove_back`](../mini_redis/linked_list.py#L44-L48) | 3번 |

---

## 3-3

힙은 가장 작은 항목을 항상 맨 위에 둔다. `(만료 시각, 키)`를 넣으면 맨 위가 가장 먼저 만료될 키다. 맨 위가 아직 만료되지 않았으면 나머지도 모두 아직이므로, 하나만 보고 끝낼 수 있다.

| 코드 | 하는 일 | 걸리는 시간 |
|---|---|---|
| [`peek`](../mini_redis/min_heap.py#L28-L32) | 맨 위를 본다 | O(1) |
| [`push`](../mini_redis/min_heap.py#L14-L17), [`_heapify_up`](../mini_redis/min_heap.py#L38-L45) | 맨 끝에 넣고 위로 올린다 | O(log n) |
| [`pop`](../mini_redis/min_heap.py#L19-L26), [`_heapify_down`](../mini_redis/min_heap.py#L47-L58) | 맨 위를 꺼내고 맨 끝 항목을 내린다 | O(log n) |
| [`remove_expired`](../mini_redis/store.py#L122-L130) | 꺼낸 시각이 `Record`의 시각과 같을 때만 키를 지운다 | |

만료를 바꾸거나 키를 지워도 힙의 옛 기록은 바로 찾지 않는다. 맨 위로 왔을 때 `Record`와 비교해 버린다(lazy deletion).

---

## 3-4

1. 저장할 키와 값의 크기를 계산한다. 혼자서 한도를 넘으면 아무것도 바꾸지 않고 OOM 오류를 낸다.
2. 저장하고 `used_memory`를 고친다. 덮어쓸 때는 새 크기와 옛 크기의 차이만 더한다.
3. `used_memory`가 `maxmemory`보다 큰 동안 맨 뒤의 키를 리스트와 해시맵에서 지우고, 그 크기를 뺀다.
4. 지운 개수를 `evicted_keys`에 더한다.

| 코드 | 하는 일 |
|---|---|
| [`set`](../mini_redis/store.py#L40-L62) | 1, 2번 |
| [`_evict`](../mini_redis/store.py#L132-L141) | 3, 4번 |
| [`_entry_size`](../mini_redis/store.py#L144-L146) | 크기 계산 |

캡처는 [05-lru-eviction.png](screenshots/05-lru-eviction.png)다. 사용량이 20에서 33이 되고, `user:1`(11)을 지워 22가 된다.

---

## 3-5

1. 시간이 지난 키를 먼저 지운다.
2. 해시맵에서 키를 찾는다. 없거나 1번에서 지워졌으면 `(nil)`을 돌려주고 끝낸다. 사용 순서는 바꾸지 않는다.
3. 찾았으면 사용 순서의 맨 앞으로 옮긴다.
4. 값을 `"value"` 모양으로 출력한다.

| 코드 | 하는 일 |
|---|---|
| [`execute`](../mini_redis/commands.py#L15) | 1번을 부른다 |
| [`remove_expired`](../mini_redis/store.py#L122-L130) | 1번 |
| [`get`](../mini_redis/store.py#L64-L70) | 2, 3번 |
| [`GET`](../mini_redis/commands.py#L22-L26) | 4번 |

캡처는 [03-ttl.png](screenshots/03-ttl.png)다. 만료 전에는 `"4821"`, 만료 뒤에는 `(nil)`이 나온다.

---

## 4-1

LFU는 가장 적게 사용한 키를 지운다. 해시맵은 그대로 쓰고, 사용 순서 리스트를 사용 횟수별 리스트로 바꾼다.

- `Record`에 사용 횟수를 추가한다.
- 사용 횟수마다 이중 연결 리스트를 하나씩 둔다. 횟수로 리스트를 찾는 데도 해시맵을 쓴다.
- 키를 사용하면 횟수를 1 늘리고 다음 횟수의 리스트로 옮긴다.
- 가장 작은 횟수를 기억해 두고, 지울 때 그 리스트의 맨 뒤를 뺀다.

| 바꿀 코드 | 바꿀 내용 |
|---|---|
| [`Record`](../mini_redis/store.py#L11-L17) | 사용 횟수 추가 |
| [`set`](../mini_redis/store.py#L40-L62), [`get`](../mini_redis/store.py#L64-L70) | `move_to_front` 대신 다음 횟수의 리스트로 옮기기 |
| [`delete`](../mini_redis/store.py#L72-L82) | 키가 든 횟수의 리스트에서 빼기 |
| [`_evict`](../mini_redis/store.py#L132-L141) | 가장 작은 횟수의 리스트에서 빼기 |

---

## 4-2

키 10만 개를 `Store.set`으로 저장하며 잰 값이다(Mac, Python 3.14.6, 한 번 측정).

| 측정 | 결과 |
|---|---|
| `SET` 한 번의 중간값 | 약 0.003밀리초 |
| 가장 느린 `SET` | 약 627밀리초(98,305번째 키, 칸을 2배로 늘린 때) |
| 같은 키에 `EXPIRE` 10만 번 | 힙에 기록 10만 개가 남음 |

| 병목 | 코드 | 개선 방법 |
|---|---|---|
| 확장할 때 모든 키를 한 번에 옮긴다 | [`_resize`](../mini_redis/hash_map.py#L95-L103) | 명령마다 몇 칸씩 나눠 옮긴다 |
| `KEYS`가 모든 키를 훑는다 | [`keys`](../mini_redis/hash_map.py#L60-L68) | 일부씩 나눠서 돌려준다 |
| 옛 만료 기록이 힙에 쌓인다 | [`expire`](../mini_redis/store.py#L96-L105) | 옛 기록이 많아지면 힙을 새로 만든다 |

---

## 4-3

지금은 키와 값의 바이트 수만 센다. 노드, 포인터, 버킷까지 세면 다음이 달라진다.

- 같은 데이터도 사용량이 커져서, 같은 한도에서 키가 더 빨리 지워진다.
- 값이 짧을수록 오버헤드의 비중이 커진다.
- 칸을 2배로 늘릴 때 키를 하나만 넣어도 사용량이 크게 뛴다.
- 언어, 버전, 구현 방법에 따라 객체 크기가 달라서, 같은 명령을 실행해도 결과가 달라진다.

공정하게 비교하려면 다음과 같이 보정한다.

- 실제 크기를 재는 대신 키 하나, 칸 하나의 오버헤드를 정해진 바이트 수로 통일한다.
- 데이터 크기와 오버헤드를 `INFO memory`에서 나눠 보여 준다.
- 한도를 오버헤드만큼 늘려서 비교한다.

| 바꿀 코드 | 바꿀 내용 |
|---|---|
| [`_entry_size`](../mini_redis/store.py#L144-L146) | 키 하나의 오버헤드를 더한다 |
| [`_resize`](../mini_redis/hash_map.py#L95-L103) | 늘어난 칸의 오버헤드를 알린다 |
| [`_memory_info`](../mini_redis/commands.py#L93-L99) | 데이터와 오버헤드를 나눠 출력한다 |
