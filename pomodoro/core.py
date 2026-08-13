# -*- coding: utf-8 -*-
"""番茄钟核心计时逻辑(纯 Python,不依赖 Qt,可独立单元测试)。

模型:一个循环 = 一个番茄(work) + 一个休息(rest)。
可配置:番茄时长、休息时长、循环次数。

时间源通过 now 参数注入:测试时传假时间,GUI 里传 time.monotonic()。
所有时间单位均为秒(浮点)。
"""

from __future__ import annotations

LABEL = {
    "work": "专注工作",
    "rest": "休息",
}


class PomodoroTimer:
    def __init__(self, work: int = 25 * 60, rest: int = 5 * 60, cycles: int = 4) -> None:
        self.work_seconds = float(work)
        self.rest_seconds = float(rest)
        self.cycles = int(cycles)
        self.mode = "work"
        self.running = False
        self.completed_work = 0
        self.done = False
        self.total_seconds = self.work_seconds
        self.remaining_seconds = self.total_seconds
        self._end_time: float | None = None

    # ---- 配置 ----
    def configure(self, work: int, rest: int, cycles: int) -> None:
        """更新番茄时长/休息时长/循环次数,并重置到初始状态。"""
        self.work_seconds = float(work)
        self.rest_seconds = float(rest)
        self.cycles = int(cycles)
        self.reset()

    def _duration(self, mode: str) -> float:
        return self.work_seconds if mode == "work" else self.rest_seconds

    # ---- 状态查询 ----
    def remaining(self, now: float) -> float:
        """当前剩余秒数。"""
        if self.running and self._end_time is not None:
            return max(0.0, self._end_time - now)
        return self.remaining_seconds

    def format(self, now: float) -> str:
        s = int(round(self.remaining(now)))
        return f"{s // 60:02d}:{s % 60:02d}"

    def progress(self, now: float) -> float:
        """已流逝比例 0~1(用于进度环)。"""
        if self.total_seconds <= 0:
            return 0.0
        return 1.0 - (self.remaining(now) / self.total_seconds)

    # ---- 操作 ----
    def switch_mode(self, mode: str) -> None:
        self.mode = mode
        self.total_seconds = self._duration(mode)
        self.remaining_seconds = self.total_seconds
        self.running = False
        self._end_time = None

    def start(self, now: float) -> None:
        self._end_time = now + self.remaining_seconds
        self.running = True

    def pause(self, now: float) -> None:
        if self.running:
            self.remaining_seconds = max(0.0, self._end_time - now)
            self.running = False
            self._end_time = None

    def toggle(self, now: float) -> None:
        if self.running:
            self.pause(now)
        else:
            self.start(now)

    def reset(self) -> None:
        """回到初始状态:从第一个番茄重新开始(保留已配置的时长/次数)。"""
        self.completed_work = 0
        self.done = False
        self.switch_mode("work")

    def skip(self) -> str:
        """跳过当前段,推进到下一段。返回事件字符串。"""
        return self._advance(skipped=True)

    def _advance(self, skipped: bool = False) -> str:
        """推进到下一段。返回事件:
        'work_done' 番茄结束进休息, 'rest_done' 休息结束进下一番茄,
        'all_done' 全部循环完成。"""
        if self.mode == "work":
            if not skipped:
                self.completed_work += 1
            self.switch_mode("rest")
            return "work_done"
        else:  # rest 结束
            if self.completed_work >= self.cycles:
                self.done = True
                self.running = False
                self._end_time = None
                return "all_done"
            self.switch_mode("work")
            return "rest_done"

    def tick(self, now: float) -> str | None:
        """推进一帧。自然到时时推进并返回事件字符串,否则返回 None。"""
        if self.running and self._end_time is not None and now >= self._end_time:
            return self._advance(skipped=False)
        return None
