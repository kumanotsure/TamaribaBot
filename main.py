# main.py

from database.database import Database
import logging
import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv


# .env ファイルから環境変数を読み込む
load_dotenv()

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)

logger = logging.getLogger("CommunityHubBot")


class CommunityHubBot(commands.Bot):

    def __init__(self):
        # DiscordのIntent設定
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix="!",
            intents=intents,
        )

        self.db = Database()

    async def setup_hook(self):
        await self.db.initialize()

        """Bot起動時に一度だけ実行される処理"""

        logger.info("Cogの読み込みを開始します...")

        cogs_dir = Path(__file__).parent / "cogs"

        # cogsフォルダ内のPythonファイルを検索
        if cogs_dir.exists():
            for file in cogs_dir.rglob("*.py"):

                # __init__.py は読み込まない
                if file.name == "__init__.py":
                    continue

                # ファイルパスをCogのモジュール名に変換
                relative_path = file.relative_to(
                    Path(__file__).parent
                ).with_suffix("")

                extension = ".".join(relative_path.parts)

                try:
                    await self.load_extension(extension)
                    logger.info(f"読み込み成功: {extension}")

                except Exception:
                    logger.exception(f"読み込み失敗: {extension}")

        # スラッシュコマンドをDiscordに同期
        await self.tree.sync()

        logger.info("スラッシュコマンドの同期が完了しました！")

    async def on_ready(self):
        """Discordへの接続完了時に実行"""

        logger.info(f"ログイン成功: {self.user}")
        logger.info(f"Bot ID: {self.user.id}")


# Botの起動
def main():
    token = os.getenv("DISCORD_TOKEN")

    if not token:
        raise RuntimeError(
            "DISCORD_TOKENが設定されていません。.envを確認してください。"
        )

    bot = CommunityHubBot()
    bot.run(token)


if __name__ == "__main__":
    main()