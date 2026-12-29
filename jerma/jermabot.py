import os
from typing import Any

from discord import Guild
from discord.ext import commands
from guild_info import GuildInfo


class JermaBot(commands.Bot):
    """Base JermaBot class."""
    tts_engine: Any
    jtts_engine: Any

    def __init__(self, path: str, track: str | None = None, **kwargs):
        """
        Construct JermaBot.

        Sets the path and guild_info attrs to be accessed by cogs. Calls
        its superclass's constructor as well.
        """
        self.path = path
        self.track = track
        self.guild_infos: dict[int, GuildInfo] = dict()
        self._commands_synced = False
        super().__init__(**kwargs)

    def get_cog(self, name: str) -> Any:
        return super().get_cog(name)

    async def setup_hook(self) -> None:
        await self.load_extension('cogs.admin')
        await self.load_extension('cogs.sound_player')
        await self.load_extension('cogs.control')
        await self.load_extension('cogs.tts')
        await self.load_extension('cogs.fun')
        await self.load_extension('cogs.presence')
        await self.load_extension('cogs.guild_sounds')
        await self.load_extension('cogs.agent')
        await self.load_extension('cogs.deploy')
        return await super().setup_hook()

    async def on_ready(self):
        """Initialize some important data and indicate startup success."""
        if len(self.get_guildinfos()) == 0:
            self.initialize_guild_infos()

        print(f'Logged into {len(self.guilds)} guilds:')
        for guild in list(self.guilds):
            print(f'\t{guild.name}:{guild.id}')
        print("Let's fucking go, bois.")
        await self.sync_global_commands()

    async def sync_global_commands(self):
        """Sync global commands once.

        This needs to be called from `on_ready` instead of `setup_hook` so
        that it only runs once JermaBot is healthy. Otherwise we risk
        calling the sync endpoint in a loop and hitting rate limits.
        """
        if self._commands_synced:
            return
        self._commands_synced = True

        try:
            synced = await self.tree.sync()
            print(f'Synced {len(synced)} global commands.')
        except Exception as e:
            print(f'Failed to sync global commands: {e}')

    def get_guildinfos(self) -> dict[int, GuildInfo]:
        """Return a GuildInfo object for the given guild id."""
        return self.guild_infos

    def get_guildinfo(self, gid: int) -> GuildInfo:
        """Return a GuildInfo object for the given guild id."""
        return self.guild_infos[gid]

    def make_guildinfo(self, guild: Guild):
        """Set a guildinfo object to a certain id."""
        self.guild_infos[guild.id] = GuildInfo(guild)

    def initialize_guild_infos(self):
        """Construct dictionary of guildinfo objects."""
        for guild in self.guilds:
            os.makedirs(os.path.join(
                'guilds', f'{guild.id}', 'sounds'), exist_ok=True)
            self.guild_infos[guild.id] = GuildInfo(guild)
