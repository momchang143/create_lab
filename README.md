# create_lab

재미있는 Python 실험/데모 모음.

## 🌀 maze.py — 미로 생성 + A\* 길찾기 시각화

터미널에서 미로가 한 칸씩 만들어지고, A\* 알고리즘이 출구로 가는
최단 경로를 색깔로 찾아가는 과정을 보여줍니다. **표준 라이브러리만**
사용하므로 설치할 게 없습니다.

```bash
python3 maze.py                      # 기본 크기로 애니메이션
python3 maze.py --width 51 --height 25
python3 maze.py --seed 42            # 같은 미로 재현
python3 maze.py --speed 0.005        # 더 빠르게
python3 maze.py --no-animate         # 결과만 즉시 출력
python3 maze.py --seed 42 --png out.png   # 결과를 PNG 이미지로 저장
python3 maze.py --png big.png --scale 12  # 칸당 픽셀 크기 조절
```

> 📱 터미널이 없거나 휴대폰에서 결과를 보고 싶다면 `--png`를 쓰세요.
> 외부 라이브러리 없이 `zlib`만으로 PNG를 직접 인코딩합니다.

색상 의미:
- 🟢 시작 · 🔴 도착
- 🟡 최종 최단 경로
- 청록 = A\*가 탐색한 칸 · 파랑 = 탐색 중인 칸
- 회색 = 벽

> 색상/애니메이션은 TTY(실제 터미널)에서만 켜지며, 파이프로
> 넘기거나 `--no-animate`를 쓰면 흑백 ASCII로 출력됩니다.

### 동작 원리
1. **생성**: 재귀적 백트래킹(randomized DFS)으로 통로를 파냅니다.
2. **길찾기**: A\*(맨해튼 거리 휴리스틱)로 좌상단→우하단 최단 경로 탐색.
