import logging
import time

import BigWorld
from PlayerEvents import g_playerEvents
from adisp import adisp_process
from gui import SystemMessages
from gui.Scaleform.daapi.view.lobby.clans.clan_helpers import getClanSupplyEnabled
from gui.clans.clan_cache import g_clanCache
from gui.clans.data_wrapper.clan_supply import QuestStatus
from gui.wgcg.clan_supply.contexts import ClaimRewardsCtx, PostQuestsInfoCtx, QuestsInfoCtx
from gui.wgnc import g_wgncEvents
from gui.wgnc.settings import WGNC_DATA_PROXY_TYPE
from helpers import dependency
from skeletons.gui.app_loader import GuiGlobalSpaceID, IAppLoader
from skeletons.gui.web import IWebController


_LOGGER = logging.getLogger('AutoPointsOfDuty')
_POLL_INTERVAL = 45.0
_CLAIM_COOLDOWN = 30.0


class RewardCollector(object):
    _app_loader = dependency.descriptor(IAppLoader)
    _web = dependency.descriptor(IWebController)

    def __init__(self):
        self._lobby_open = False
        self._timer = None
        self._check_at = 0.0
        self._active_check = None
        self._next_claim_at = 0.0
        self._cycle_end = None
        self._claimed = set()
        self._checked_this_connection = False

    def start(self):
        g_playerEvents.onBattleResultsReceived += self._on_battle_results
        g_wgncEvents.onProxyDataItemShowByDefault += self._on_quest_update
        _LOGGER.info('Loaded with the game request queue enabled')

    def stop(self):
        self.disconnect()
        g_playerEvents.onBattleResultsReceived -= self._on_battle_results
        g_wgncEvents.onProxyDataItemShowByDefault -= self._on_quest_update

    def enter_lobby(self):
        self._lobby_open = True
        self._schedule(3.0)

    def leave_lobby(self):
        self._lobby_open = False
        self._active_check = None
        if self._timer is not None:
            BigWorld.cancelCallback(self._timer)
            self._timer = None

    def disconnect(self):
        self.leave_lobby()
        self._next_claim_at = 0.0
        self._cycle_end = None
        self._claimed.clear()
        self._checked_this_connection = False

    def _on_battle_results(self, *_):
        self._schedule(3.0)

    def _on_quest_update(self, _, item):
        if (item.getType() == WGNC_DATA_PROXY_TYPE.CLAN_SUPPLY_QUEST_UPDATE
                and item.getStatus() == QuestStatus.REWARD_AVAILABLE):
            self._schedule(1.0)

    def _schedule(self, delay):
        if not self._lobby_open:
            return

        check_at = time.time() + delay
        if self._timer is not None:
            if self._check_at <= check_at:
                return
            BigWorld.cancelCallback(self._timer)

        self._timer = BigWorld.callback(delay, self._tick)
        self._check_at = check_at

    def _can_request(self):
        return (self._lobby_open
                and self._app_loader.getSpaceID() == GuiGlobalSpaceID.LOBBY
                and g_clanCache.isInClan and getClanSupplyEnabled()
                and self._web.isAvailable())

    def _tick(self):
        self._timer = None
        self._schedule(_POLL_INTERVAL)
        if self._active_check is None and self._can_request():
            self._active_check = object()
            self._check_rewards(self._active_check)

    @adisp_process
    def _check_rewards(self, check):
        try:
            ctx = QuestsInfoCtx()
            # All clan web requests share a cooldown, including the client's own requests.
            response = yield self._web.sendRequest(ctx=ctx, allowDelay=True)
            if check is not self._active_check or not response.isSuccess():
                return

            data = ctx.getDataObj(response.data)
            if not data.quests and self._can_request():
                # The game's Tour Missions screen uses the same fallback for an empty cycle.
                ctx = PostQuestsInfoCtx()
                response = yield self._web.sendRequest(ctx=ctx, allowDelay=True)
                if check is not self._active_check or not response.isSuccess():
                    return
                data = ctx.getDataObj(response.data)

            if not data.enabled or not self._can_request():
                return

            if not self._checked_this_connection:
                try:
                    SystemMessages.pushMessage(u'<b>Tour Missions auto-claim enabled</b>',
                                               type=SystemMessages.SM_TYPE.Information)
                except Exception:
                    _LOGGER.exception('Unable to show the Tour Missions activation message')
                else:
                    self._checked_this_connection = True
                    _LOGGER.info('Tour Missions checked in the garage')

            if data.cycle_end != self._cycle_end:
                self._cycle_end = data.cycle_end
                self._claimed.clear()

            # The client gives the previous cycle's rewards priority when both are available.
            if any((data.previous_rewards or {}).values()):
                available = {('previous',)}
            else:
                available = {('mission', quest.name) for quest in data.quests
                             if quest.status == QuestStatus.REWARD_AVAILABLE}

            now = time.time()
            if not available.difference(self._claimed) or now < self._next_claim_at:
                return

            self._next_claim_at = now + _CLAIM_COOLDOWN
            response = yield self._web.sendRequest(ctx=ClaimRewardsCtx(), allowDelay=True)
            if check is not self._active_check:
                return
            if response.isSuccess():
                self._claimed.update(available)
                self._next_claim_at = time.time() + 5.0
                self._schedule(5.0)
                _LOGGER.info('Tour Missions reward claim confirmed')
            else:
                _LOGGER.warning('Tour Missions reward claim failed (code %s)', response.getCode())
        except Exception:
            _LOGGER.exception('Unable to check Tour Missions rewards')
        finally:
            if check is self._active_check:
                self._active_check = None


_collector = RewardCollector()


def init():
    _collector.start()


def fini():
    _collector.stop()


def onAccountShowGUI(_):
    _collector.enter_lobby()


def onAccountBecomeNonPlayer():
    _collector.leave_lobby()


def onAvatarBecomePlayer():
    _collector.leave_lobby()


def onDisconnected():
    _collector.disconnect()
