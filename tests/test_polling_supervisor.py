import asyncio

import pytest

from app.services.polling_supervisor import run_polling_supervisor


class FailingOnceDispatcher:
    def __init__(self):
        self.attempts = 0
        self.restarted = asyncio.Event()

    async def start_polling(self, bot, *, handle_signals):
        assert handle_signals is False
        self.attempts += 1
        if self.attempts == 1:
            raise RuntimeError("temporary polling failure")
        self.restarted.set()
        await asyncio.Future()


class ReturningOnceDispatcher:
    def __init__(self):
        self.attempts = 0
        self.restarted = asyncio.Event()

    async def start_polling(self, bot, *, handle_signals):
        assert handle_signals is False
        self.attempts += 1
        if self.attempts == 1:
            return
        self.restarted.set()
        await asyncio.Future()


@pytest.mark.asyncio
async def test_supervisor_restarts_polling_after_exception_and_cleans_up():
    dispatcher = FailingOnceDispatcher()
    status = {"active": False}
    task = asyncio.create_task(
        run_polling_supervisor(
            dispatcher,
            object(),
            status,
            initial_retry_delay=0.001,
            max_retry_delay=0.01,
        )
    )

    await asyncio.wait_for(dispatcher.restarted.wait(), timeout=1)
    assert dispatcher.attempts == 2
    assert status["active"] is True

    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert status["active"] is False


@pytest.mark.asyncio
async def test_supervisor_restarts_polling_after_unexpected_normal_return():
    dispatcher = ReturningOnceDispatcher()
    status = {"active": False}
    task = asyncio.create_task(
        run_polling_supervisor(
            dispatcher,
            object(),
            status,
            initial_retry_delay=0.001,
            max_retry_delay=0.01,
        )
    )

    await asyncio.wait_for(dispatcher.restarted.wait(), timeout=1)
    assert dispatcher.attempts == 2
    assert status["active"] is True

    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task

    assert status["active"] is False
