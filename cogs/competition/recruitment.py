import discord
from discord import app_commands
from discord.ext import commands


class RecruitmentCog(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.recruitments = {}
        self.next_recruitment_id = 1

    def create_recruitment_embed(self, recruitment):
        participants = recruitment["participants"]
        max_people = recruitment["max_people"]

        if participants:
            participant_text = "\n".join(
                f"{i + 1}. <@{user_id}>"
                for i, user_id in enumerate(participants)
            )
        else:
            participant_text = "まだ参加者はいません"

        if recruitment["started"]:
            embed = discord.Embed(
                title="🎵 プロセカ対抗戦",
                description="⚔️ **対抗戦が開始しました！**\n\n観戦者はぜひVCへ！🎤",
                color=discord.Color.green(),
            )
        else:
            embed = discord.Embed(
                title="🎵 プロセカ対抗戦 募集",
                description=recruitment["description"],
                color=discord.Color.blue(),
            )

            embed.add_field(
                name="🕐 開催時間",
                value=recruitment["time"],
                inline=False,
            )

        embed.add_field(
            name=f"👥 参加者 {len(participants)} / {max_people}",
            value=participant_text,
            inline=False,
        )

        embed.set_footer(text=f"募集主: {recruitment['host_name']}")

        return embed

    @app_commands.command(
        name="対抗戦募集",
        description="プロセカ対抗戦の参加者を募集します"
    )
    @app_commands.describe(
        人数="募集する人数",
        時間="開催日時",
        説明="募集内容の説明"
    )
    async def recruitment(
        self,
        interaction: discord.Interaction,
        人数: int,
        時間: str,
        説明: str
    ):
        if 人数 < 2:
            await interaction.response.send_message(
                "⚠️ 募集人数は2人以上にしてください。",
                ephemeral=True
            )
            return

        if 人数 > 10:
            await interaction.response.send_message(
                "⚠️ 募集人数は10人以下にしてください。\n\n"
                "プロセカ対抗戦は1チーム最大5人です。",
                ephemeral=True
            )
            return

        recruitment_id = self.next_recruitment_id
        self.next_recruitment_id += 1

        recruitment_data = {
            "id": recruitment_id,
            "host_id": interaction.user.id,
            "host_name": interaction.user.display_name,
            "max_people": 人数,
            "time": 時間,
            "description": 説明,
            "participants": [interaction.user.id],
            "closed": False,
            "started": False,
            "thread": None,
        }

        self.recruitments[recruitment_id] = recruitment_data

        embed = self.create_recruitment_embed(recruitment_data)
        view = RecruitmentView(self, recruitment_id)

        await interaction.response.send_message(
            embed=embed,
            view=view
        )


class RecruitmentView(discord.ui.View):

    def __init__(self, cog, recruitment_id):
        super().__init__(timeout=None)
        self.cog = cog
        self.recruitment_id = recruitment_id

    @discord.ui.button(
        label="参加",
        style=discord.ButtonStyle.success,
        emoji="🟢"
    )
    async def join_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        recruitment = self.cog.recruitments.get(self.recruitment_id)

        if recruitment is None:
            await interaction.response.send_message(
                "⚠️ この募集は存在しません。",
                ephemeral=True
            )
            return

        if recruitment["closed"]:
            await interaction.response.send_message(
                "🔒 この募集は終了しています。",
                ephemeral=True
            )
            return

        user_id = interaction.user.id

        if user_id in recruitment["participants"]:
            await interaction.response.send_message(
                "⚠️ すでに参加しています！",
                ephemeral=True
            )
            return

        recruitment["participants"].append(user_id)

        if len(recruitment["participants"]) >= recruitment["max_people"]:
            recruitment["closed"] = True
            self.join_button.disabled = True

        await interaction.response.edit_message(
            embed=self.cog.create_recruitment_embed(recruitment),
            view=self
        )

    @discord.ui.button(
        label="辞退",
        style=discord.ButtonStyle.danger,
        emoji="🔴"
    )
    async def leave_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        recruitment = self.cog.recruitments.get(self.recruitment_id)

        if recruitment is None:
            await interaction.response.send_message(
                "⚠️ この募集は存在しません。",
                ephemeral=True
            )
            return

        user_id = interaction.user.id

        if user_id not in recruitment["participants"]:
            await interaction.response.send_message(
                "⚠️ あなたは参加していません。",
                ephemeral=True
            )
            return

        recruitment["participants"].remove(user_id)
        recruitment["closed"] = False
        self.join_button.disabled = False

        await interaction.response.edit_message(
            embed=self.cog.create_recruitment_embed(recruitment),
            view=self
        )

    @discord.ui.button(
        label="募集削除",
        style=discord.ButtonStyle.danger,
        emoji="🗑️"
    )
    async def delete_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        recruitment = self.cog.recruitments.get(self.recruitment_id)

        if recruitment is None:
            await interaction.response.send_message(
                "⚠️ この募集はすでに削除されています。",
                ephemeral=True
            )
            return

        if interaction.user.id != recruitment["host_id"]:
            await interaction.response.send_message(
                "⚠️ 募集主しか募集を削除できません。",
                ephemeral=True
            )
            return

        del self.cog.recruitments[self.recruitment_id]

        await interaction.response.edit_message(
            content="🗑️ **この募集は削除されました。**",
            embed=None,
            view=None
        )

    @discord.ui.button(
        label="対抗戦開始",
        style=discord.ButtonStyle.primary,
        emoji="⚔️"
    )
    async def start_button(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        recruitment = self.cog.recruitments.get(self.recruitment_id)

        if recruitment is None:
            await interaction.response.send_message(
                "⚠️ この募集は存在しません。",
                ephemeral=True
            )
            return

        if interaction.user.id != recruitment["host_id"]:
            await interaction.response.send_message(
                "⚠️ 募集主しか対抗戦を開始できません。",
                ephemeral=True
            )
            return

        if recruitment["started"]:
            await interaction.response.send_message(
                "⚠️ 対抗戦はすでに開始しています。",
                ephemeral=True
            )
            return

        participants = recruitment["participants"]

        if len(participants) < 2:
            await interaction.response.send_message(
                "⚠️ 参加者が2人以上必要です。",
                ephemeral=True
            )
            return

        if len(participants) % 2 != 0:
            await interaction.response.send_message(
                "⚠️ 参加者が奇数です。\n\n"
                "観戦する人に募集パネルから辞退してもらってください。",
                ephemeral=True
            )
            return

        team_size = len(participants) // 2

        if team_size > 5:
            await interaction.response.send_message(
                "⚠️ 1チームの最大人数は5人です。",
                ephemeral=True
            )
            return

        match_cog = self.cog.bot.get_cog("MatchCog")

        if match_cog is None:
            await interaction.response.send_message(
                "⚠️ 対抗戦システムの読み込みに失敗しています。",
                ephemeral=True
            )
            return

        from cogs.competition.match import (
            MatchData,
            MatchControlView,
            cancel_match_thread_close,
            schedule_match_thread_close,
        )

        match_id = self.recruitment_id

        match = MatchData(
            host_id=recruitment["host_id"],
            participants=list(participants),
        )

        match_cog.matches[match_id] = match

        recruitment["started"] = True
        recruitment["closed"] = True

        self.clear_items()

        end_button = discord.ui.Button(
            label="対抗戦終了",
            style=discord.ButtonStyle.danger,
            emoji="🏁"
        )

        async def end_button_callback(
            end_interaction: discord.Interaction
        ):
            recruitment_data = self.cog.recruitments.get(match_id)

            if recruitment_data is not None:
                if end_interaction.user.id != recruitment_data["host_id"]:
                    await end_interaction.response.send_message(
                        "⚠️ 募集主しか対抗戦を終了できません。",
                        ephemeral=True
                    )
                    return

            active_match = match_cog.matches.pop(match_id, None)
            self.cog.recruitments.pop(match_id, None)

            self.clear_items()

            await end_interaction.response.edit_message(
                content=(
                    "🏁 **今日の対抗戦は終了しました！**\n\n"
                    "参加してくれたみんなありがとうございました！\n"
                    "⏳ *終了から10分後、スレッドは自動的にクローズされます。*"
                ),
                embed=None,
                view=self
            )

            target_thread = None
            if active_match and isinstance(active_match.thread, discord.Thread):
                target_thread = active_match.thread
            elif recruitment_data and isinstance(recruitment_data.get("thread"), discord.Thread):
                target_thread = recruitment_data["thread"]

            if target_thread:
                helper_match = active_match or MatchData(
                    host_id=end_interaction.user.id,
                    participants=[],
                    thread=target_thread,
                )
                schedule_match_thread_close(helper_match, target_thread)

        end_button.callback = end_button_callback
        self.add_item(end_button)

        await interaction.response.edit_message(
            embed=self.cog.create_recruitment_embed(recruitment),
            view=self
        )

        try:
            thread_name = f"⚔️ プロセカ対抗戦ルーム ({recruitment['time']})"
            try:
                thread = await interaction.message.create_thread(
                    name=thread_name,
                    type=discord.ChannelType.private_thread,
                    invitable=False,
                    auto_archive_duration=1440,
                )
            except Exception:
                thread = await interaction.message.create_thread(
                    name=thread_name,
                    auto_archive_duration=1440,
                )

            for uid in participants:
                member = interaction.guild.get_member(uid) if interaction.guild else None
                if member and not member.bot:
                    try:
                        await thread.add_user(member)
                    except Exception:
                        pass

            match.thread = thread
            recruitment["thread"] = thread
            cancel_match_thread_close(match)

            participant_mentions = " ".join(
                f"<@{user_id}>" for user_id in participants
            )

            control_view = MatchControlView(
                match_cog,
                match_id
            )

            await thread.send(
                f"⚔️ **対抗戦専用スレッドが作成されました！**\n\n"
                f"招待メンバー: {participant_mentions}\n\n"
                f"🔴 **TEAM A**: (未設定)\n"
                f"🔵 **TEAM B**: (未設定)\n\n"
                "まずは下のボタンから**「チーム分けとルール設定」**を行ってください！\n"
                "主催者は `/曲選択` コマンドで曲を登録してください！",
                view=control_view
            )

            await interaction.followup.send(
                f"✅ 対抗戦を開始し、専用スレッドを作成しました！ 👉 {thread.mention}",
                ephemeral=True
            )

        except Exception:
            import logging

            logging.exception("対抗戦スレッド作成エラー")

            await interaction.followup.send(
                "⚠️ スレッドの作成に失敗しました。"
                "Botの権限を確認してください。",
                ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(RecruitmentCog(bot))