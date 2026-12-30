from __future__ import annotations

import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from oms.core.config import assert_writable_path


@contextmanager
def file_mutex_lock(
    lock_path: Path,
    *,
    data_root: Path | None = None,
    timeout_sec: float = 300.0,
    poll_interval_sec: float = 0.2,
) -> Iterator[None]:
    """跨进程互斥锁：防止本地 GPU TTS 并发抢显存 OOM。"""
    safe_lock = assert_writable_path(lock_path, data_root)
    safe_lock.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + timeout_sec

    fd: int | None = None
    while True:
        try:
            fd = os.open(str(safe_lock), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            os.write(fd, f"pid={os.getpid()} ts={time.time():.3f}\n".encode("utf-8"))
            break
        except FileExistsError:
            try:
                if safe_lock.exists() and (time.time() - safe_lock.stat().st_mtime) > 1800:
                    safe_lock.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.monotonic() >= deadline:
                raise TimeoutError(f"等待 GPU 互斥锁超时 ({timeout_sec}s): {safe_lock}")
            time.sleep(poll_interval_sec)

    try:
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            safe_lock.unlink(missing_ok=True)
        except OSError:
            pass
