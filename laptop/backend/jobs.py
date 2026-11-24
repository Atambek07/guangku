"""Очередь задач печати и отслеживание прогресса + фоновый процессор задач."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable, Any


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    DONE = "done"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class Job:
    id: str
    name: str
    gcode: str
    status: JobStatus = JobStatus.QUEUED
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    finished_at: Optional[float] = None
    line: int = 0
    total: int = 0
    progress: float = 0.0
    message: str = ""


class JobQueue:
    def __init__(self):
        self._jobs: dict = {}
        self._current: Optional[Job] = None
        self._lock = threading.Lock()
        
        # Фоновый процессор
        self._processor_thread: Optional[threading.Thread] = None
        self._stop_processor = threading.Event()
        self._processor_callback: Optional[Callable[[Job], Any]] = None
        
    def set_processor_callback(self, callback: Callable[[Job], Any]) -> None:
        """Установить функцию-обработчик для запуска джобы (stream_gcode)."""
        self._processor_callback = callback

    def add(self, name: str, gcode: str) -> Job:
        job = Job(id=str(uuid.uuid4()), name=name, gcode=gcode)
        with self._lock:
            self._jobs[job.id] = job
        return job

    def get(self, job_id: str) -> Optional[Job]:
        with self._lock:
            return self._jobs.get(job_id)

    def list(self):
        with self._lock:
            return sorted(self._jobs.values(), key=lambda j: j.created_at, reverse=True)

    def set_current(self, job: Optional[Job]) -> None:
        with self._lock:
            self._current = job

    def current(self) -> Optional[Job]:
        with self._lock:
            return self._current

    def update_progress(self, line: int, total: int, status: JobStatus, message: str = "") -> None:
        with self._lock:
            if self._current:
                self._current.line = line
                self._current.total = total
                self._current.progress = round(100.0 * line / total, 1) if total else 0.0
                self._current.status = status
                if message:
                    self._current.message = message
                if status in (JobStatus.DONE, JobStatus.STOPPED, JobStatus.ERROR):
                    self._current.finished_at = time.time()
                    if status == JobStatus.DONE and not self._current.started_at:
                        self._current.started_at = self._current.created_at
    
    def start_job(self, job_id: str) -> bool:
        """Начать выполнение джобы по ID."""
        job_to_run = None
        with self._lock:
            job = self._jobs.get(job_id)
            if not job or job.status != JobStatus.QUEUED:
                return False
            job.status = JobStatus.RUNNING
            job.started_at = time.time()
            self._current = job
            job_to_run = job
            # Запускаем процессор если не запущен
            if not self._processor_thread or not self._processor_thread.is_alive():
                self._stop_processor.clear()
                self._processor_thread = threading.Thread(target=self._processor_loop, daemon=True)
                self._processor_thread.start()
        
        # Вызываем колбек сразу (без локов, чтобы не блокировать)
        if job_to_run and self._processor_callback:
            try:
                self._processor_callback(job_to_run)
            except Exception as e:
                with self._lock:
                    if self._current and self._current.id == job_to_run.id:
                        self._current.status = JobStatus.ERROR
                        self._current.message = f"Ошибка: {e}"
                        self._current.finished_at = time.time()
        return True
    
    def stop_current(self) -> bool:
        """Остановить текущую джобу."""
        with self._lock:
            if self._current and self._current.status == JobStatus.RUNNING:
                self._current.status = JobStatus.STOPPED
                self._current.finished_at = time.time()
                self._current.message = "Остановлено пользователем"
                return True
            return False
    
    def pause_current(self) -> bool:
        """Поставить текущую джобу на паузу."""
        with self._lock:
            if self._current and self._current.status == JobStatus.RUNNING:
                self._current.status = JobStatus.PAUSED
                self._current.message = "На паузе"
                return True
            return False
    
    def resume_current(self) -> bool:
        """Возобновить текущую джобу."""
        with self._lock:
            if self._current and self._current.status == JobStatus.PAUSED:
                self._current.status = JobStatus.RUNNING
                self._current.message = "Возобновлено"
                return True
            return False
    
    def _processor_loop(self) -> None:
        """Фоновый цикл обработки очереди."""
        while not self._stop_processor.is_set():
            with self._lock:
                # Если есть текущая джоба и она ещё выполняется — ждём
                if self._current and self._current.status in (JobStatus.RUNNING, JobStatus.PAUSED):
                    pass  # просто ждём ниже
                else:
                    # Ищем следующую queued джобу
                    next_job = None
                    for job in sorted(self._jobs.values(), key=lambda j: j.created_at):
                        if job.status == JobStatus.QUEUED:
                            next_job = job
                            break
                    
                    if next_job:
                        next_job.status = JobStatus.RUNNING
                        next_job.started_at = time.time()
                        self._current = next_job
                        job_to_run = next_job
                    else:
                        job_to_run = None
                    
                    if job_to_run and self._processor_callback:
                        try:
                            self._processor_callback(job_to_run)
                        except Exception as e:
                            with self._lock:
                                if self._current and self._current.id == job_to_run.id:
                                    self._current.status = JobStatus.ERROR
                                    self._current.message = f"Ошибка: {e}"
                                    self._current.finished_at = time.time()
            
            # Небольшая пауза между проверками
            time.sleep(0.5)
        
        with self._lock:
            self._processor_thread = None
    
    def shutdown(self) -> None:
        """Остановить процессор."""
        self._stop_processor.set()
        if self._processor_thread and self._processor_thread.is_alive():
            self._processor_thread.join(timeout=2.0)
