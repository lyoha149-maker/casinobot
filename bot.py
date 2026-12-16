import asyncio
import signal
import telebot
from aiogram import Bot, Dispatcher, BaseMiddleware
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import TOKEN, PORT
from database import load_system_state, db_flush_worker, flush_dirty_sync, is_v2_user
from handlers import main_hub, empire, trade, games, admin
from handlers.trade import refund_all_active_trades
from handlers.games import refund_all_active_games
import v1_legacy

class VersionRouterMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        if user and not is_v2_user(user.id):
            raw = event.model_dump(by_alias=True, exclude_none=True)
            await asyncio.to_thread(
                lambda: v1_legacy.bot.process_new_updates([telebot.types.Update.de_json(raw)])
            )
            return
        return await handler(event, data)

async def handle_keepalive(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    try:
        await reader.read(1024)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 13\r\n\r\nBot is alive!")
        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()

def graceful_shutdown(*_):
    refund_all_active_games()
    refund_all_active_trades()
    flush_dirty_sync()

async def main():
    load_system_state()
    server = await asyncio.start_server(handle_keepalive, "0.0.0.0", PORT)

    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.update.outer_middleware(VersionRouterMiddleware())

    dp.include_router(admin.router)
    dp.include_router(main_hub.router)
    dp.include_router(empire.router)
    dp.include_router(trade.router)
    dp.include_router(games.router)

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            loop.add_signal_handler(sig, graceful_shutdown)
        except NotImplementedError:
            pass

    asyncio.create_task(db_flush_worker())

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=["message", "callback_query"])
    finally:
        graceful_shutdown()
        server.close()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
