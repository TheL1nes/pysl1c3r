from abc import ABC, abstractmethod

__all__ = ["BaseRunResult", "IRunResult"]


class IRunResult(ABC):
    @abstractmethod
    def _handle_init(self) -> None:
        raise NotImplementedError()

    def __call__(self, line: str) -> None:
        return self._handle_runtime(line)

    @abstractmethod
    def _handle_runtime(self, line: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    def _handle_finish(
        self, status_code: int, stderr: str | None = None
    ) -> None:
        raise NotImplementedError()


class BaseRunResult(IRunResult, ABC):
    def __init__(self) -> None:
        super().__init__()
        self._start_time = 0.0
        self._finish_time = 0.0

    @property
    def processing_time(self) -> float:
        """Processing time in seconds"""
        return self._finish_time - self._start_time
