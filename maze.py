#!/usr/bin/env python3
"""
미로 생성기 + A* 길찾기 시각화 (Maze generator + A* pathfinding visualizer)

표준 라이브러리만 사용합니다. 터미널에서 바로 실행하세요:

    python3 maze.py                 # 기본 크기로 애니메이션 실행
    python3 maze.py --width 51 --height 25
    python3 maze.py --seed 42       # 같은 미로를 재현
    python3 maze.py --no-animate    # 즉시 결과만 출력
    python3 maze.py --speed 0.005   # 프레임 간 지연(초)

동작:
  1) 재귀적 백트래킹(randomized DFS)으로 미로를 한 칸씩 파냅니다.
  2) A* 알고리즘으로 좌상단(시작)에서 우하단(도착)까지 최단 경로를 찾습니다.
     탐색하며 방문한 칸과 최종 경로를 색으로 구분해 보여줍니다.
"""

from __future__ import annotations

import argparse
import heapq
import os
import random
import sys
import time

# ── 터미널 색상 (ANSI) ────────────────────────────────────────────────
RESET = "\033[0m"
WALL = "\033[48;5;240m  \033[0m"        # 회색 벽
PATH_CELL = "\033[48;5;236m  \033[0m"   # 어두운 통로
VISITED = "\033[48;5;24m  \033[0m"      # 탐색한 칸 (청록)
ROUTE = "\033[48;5;220m  \033[0m"       # 최종 경로 (노랑)
START = "\033[48;5;46m  \033[0m"        # 시작 (초록)
GOAL = "\033[48;5;196m  \033[0m"        # 도착 (빨강)
FRONTIER = "\033[48;5;33m  \033[0m"     # 탐색 중인 칸 (파랑)


def supports_color() -> bool:
    return sys.stdout.isatty() and os.environ.get("TERM") not in (None, "dumb")


def clear_screen() -> None:
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def home_cursor() -> None:
    sys.stdout.write("\033[H")
    sys.stdout.flush()


class Maze:
    """홀수 폭/높이 그리드. 벽=False(통로 아님), 통로=True."""

    def __init__(self, width: int, height: int, rng: random.Random):
        # 미로는 홀수 차원이어야 벽/통로 격자가 깔끔하게 맞습니다.
        self.width = width if width % 2 == 1 else width + 1
        self.height = height if height % 2 == 1 else height + 1
        self.rng = rng
        self.open = [[False] * self.width for _ in range(self.height)]
        self.start = (1, 1)
        self.goal = (self.height - 2, self.width - 2)

    def in_bounds(self, r: int, c: int) -> bool:
        return 0 <= r < self.height and 0 <= c < self.width

    def carve(self, on_step=None) -> None:
        """재귀적 백트래킹으로 통로를 파냅니다 (반복 구현)."""
        sr, sc = self.start
        self.open[sr][sc] = True
        stack = [(sr, sc)]
        while stack:
            r, c = stack[-1]
            # 두 칸 떨어진 이웃 중 아직 안 판 곳
            neighbors = []
            for dr, dc in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                nr, nc = r + dr, c + dc
                if self.in_bounds(nr, nc) and not self.open[nr][nc]:
                    neighbors.append((nr, nc, dr, dc))
            if not neighbors:
                stack.pop()
                continue
            nr, nc, dr, dc = self.rng.choice(neighbors)
            # 사이의 벽을 허물고 이동
            self.open[r + dr // 2][c + dc // 2] = True
            self.open[nr][nc] = True
            stack.append((nr, nc))
            if on_step:
                on_step()

    def neighbors4(self, r: int, c: int):
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if self.in_bounds(nr, nc) and self.open[nr][nc]:
                yield nr, nc


def astar(maze: Maze, on_step=None):
    """A* 최단 경로. (경로 리스트, 방문 집합) 반환. 경로 없으면 ([], visited)."""
    start, goal = maze.start, maze.goal

    def h(cell):  # 맨해튼 거리 휴리스틱
        return abs(cell[0] - goal[0]) + abs(cell[1] - goal[1])

    open_heap = [(h(start), 0, start)]
    came_from = {}
    g_score = {start: 0}
    visited = set()

    while open_heap:
        _, g, current = heapq.heappop(open_heap)
        if current in visited:
            continue
        visited.add(current)
        if on_step:
            on_step(current, visited)
        if current == goal:
            # 경로 재구성
            path = [current]
            while current in came_from:
                current = came_from[current]
                path.append(current)
            path.reverse()
            return path, visited
        for nb in maze.neighbors4(*current):
            tentative = g + 1
            if tentative < g_score.get(nb, 1 << 30):
                g_score[nb] = tentative
                came_from[nb] = current
                heapq.heappush(open_heap, (tentative + h(nb), tentative, nb))
    return [], visited


def render(maze: Maze, visited=None, frontier=None, path=None, color=True) -> str:
    visited = visited or set()
    frontier = frontier or set()
    path = set(path) if path else set()
    rows = []
    for r in range(maze.height):
        line = []
        for c in range(maze.width):
            cell = (r, c)
            if not color:
                # 흑백 폴백
                if cell == maze.start:
                    line.append("S ")
                elif cell == maze.goal:
                    line.append("G ")
                elif cell in path:
                    line.append("* ")
                elif maze.open[r][c]:
                    line.append("  ")
                else:
                    line.append("██")
                continue
            if cell == maze.start:
                line.append(START)
            elif cell == maze.goal:
                line.append(GOAL)
            elif cell in path:
                line.append(ROUTE)
            elif cell in frontier:
                line.append(FRONTIER)
            elif cell in visited:
                line.append(VISITED)
            elif maze.open[r][c]:
                line.append(PATH_CELL)
            else:
                line.append(WALL)
        rows.append("".join(line))
    return "\n".join(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description="미로 생성 + A* 길찾기 시각화")
    ap.add_argument("--width", type=int, default=41)
    ap.add_argument("--height", type=int, default=21)
    ap.add_argument("--seed", type=int, default=None, help="재현용 난수 시드")
    ap.add_argument("--speed", type=float, default=0.01, help="프레임 지연(초)")
    ap.add_argument("--no-animate", action="store_true", help="애니메이션 없이 결과만")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    color = supports_color()
    maze = Maze(args.width, args.height, rng)

    animate = not args.no_animate and color

    # ── 1단계: 미로 생성 ──────────────────────────────────────────
    if animate:
        clear_screen()
        steps = [0]

        def draw_carve():
            steps[0] += 1
            if steps[0] % 2 == 0:  # 매 2스텝마다 다시 그려 속도 조절
                home_cursor()
                sys.stdout.write(render(maze, color=color) + "\n")
                sys.stdout.write("\033[K미로 생성 중...\n")
                sys.stdout.flush()
                time.sleep(args.speed)

        maze.carve(on_step=draw_carve)
    else:
        maze.carve()

    # ── 2단계: A* 길찾기 ──────────────────────────────────────────
    if animate:
        astep = [0]

        def draw_search(current, visited):
            astep[0] += 1
            if astep[0] % 1 == 0:
                home_cursor()
                sys.stdout.write(
                    render(maze, visited=visited, frontier={current}, color=color) + "\n"
                )
                sys.stdout.write("\033[KA* 탐색 중... (방문 칸 %d)\n" % len(visited))
                sys.stdout.flush()
                time.sleep(args.speed)

        path, visited = astar(maze, on_step=draw_search)
    else:
        path, visited = astar(maze)

    # ── 최종 결과 ────────────────────────────────────────────────
    if animate:
        home_cursor()
    eol = "\033[K" if animate else ""  # 줄 지우기는 애니메이션 모드에서만
    sys.stdout.write(render(maze, visited=visited, path=path, color=color) + "\n")
    if path:
        sys.stdout.write(
            "%s완료! 최단 경로 길이: %d칸, A* 방문 칸: %d개 "
            "(시드 %s)\n" % (eol, len(path), len(visited), args.seed)
        )
    else:
        sys.stdout.write("%s경로를 찾지 못했습니다.\n" % eol)
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        sys.stdout.write(RESET + "\n중단됨.\n")
