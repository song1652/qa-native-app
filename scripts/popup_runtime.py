"""Smart Finder capability: dismiss a registered native popup during an element action."""
from __future__ import annotations

import logging

from scripts.smart_finder_reporting import record_intervention

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import (
    ElementClickInterceptedException, NoSuchElementException,
    StaleElementReferenceException, TimeoutException,
)
from selenium.webdriver.support.ui import WebDriverWait

from scripts.hybrid_runtime import SurfaceNotFound
from scripts.locator_registry import load_registry


log = logging.getLogger(__name__)


class PopupBlockedError(RuntimeError):
    """A registered blocker prevented continuation of the original step."""


def _visible(parent, locator):
    return [el for el in parent.find_elements(*locator) if el.is_displayed()]


def _dismiss(driver, by, value, *, intercepted):
    rules = load_registry().get("popup_rules", [])
    if not rules:
        return None
    platform = driver.capabilities["platformName"].lower()
    by = getattr(AppiumBy, by.removeprefix("AppiumBy."), by)
    rules = [r for r in rules if r["platform"] == platform and
             ([by, value] in r.get("blocked_targets", []) or
              (intercepted and "blocked_targets" not in r))]
    if not rules or driver.current_context != "NATIVE_APP":
        return None
    app = (driver.current_package if platform == "android" else
           driver.execute_script("mobile: activeAppInfo")["bundleId"])
    candidates = []
    for rule in rules:
        if rule["app"] == app:
            candidates.extend((rule, root) for root in _visible(driver, rule["popup"]))
    if not candidates:
        return None
    if len(candidates) != 1:
        raise PopupBlockedError("실행 차단: 팝업을 하나로 특정할 수 없습니다")
    rule, root = candidates[0]
    # Only descendant ID/accessibility lookups are permitted for the close button.
    if rule["close"][0] not in (AppiumBy.ID, AppiumBy.ACCESSIBILITY_ID):
        raise ValueError("팝업 닫기에는 id 또는 accessibility id를 사용하세요")
    buttons = _visible(root, rule["close"])
    if len(buttons) != 1 or not buttons[0].is_enabled():
        raise PopupBlockedError(f"실행 차단: {rule['name']} 닫기 버튼 확인 필요")
    name = rule["name"]
    record_intervention()
    log.warning("팝업 닫기 시도: %s, 원래 대상=%s", name, value)
    try:
        buttons[0].click()
    except (ElementClickInterceptedException, StaleElementReferenceException,
            NoSuchElementException) as exc:
        raise PopupBlockedError(f"실행 차단: {name} 닫기 실패") from exc
    try:
        wait = WebDriverWait(driver, 3, ignored_exceptions=(StaleElementReferenceException,))
        wait.until(lambda d: not _visible(d, rule["popup"]))
    except TimeoutException as exc:
        raise PopupBlockedError(f"실행 차단: {name} 팝업이 남아 있습니다") from exc
    return name


class ActionTarget:
    """Resolve an action target lazily; share one dismissal across clear + input."""

    def __init__(self, driver, find, by, value):
        self.driver, self.find = driver, find
        self.by, self.value = by, value
        self.element = None
        self.dismissed = None

    def _resume(self, *, intercepted=False):
        if self.dismissed:
            raise PopupBlockedError(f"실행 차단: {self.dismissed} 해제 후 원래 동작 실패")
        self.dismissed = _dismiss(self.driver, self.by, self.value, intercepted=intercepted)
        if not self.dismissed:
            return False
        try:
            self.element = self.find(self.by, self.value)
        except (NoSuchElementException, TimeoutException, SurfaceNotFound) as exc:
            raise PopupBlockedError(f"실행 차단: {self.dismissed} 해제 후 원래 대상 없음") from exc
        return True

    def _run(self, command, *args):
        if self.element is None:
            try:
                self.element = self.find(self.by, self.value)
            except (NoSuchElementException, TimeoutException, SurfaceNotFound) as exc:
                if isinstance(exc, SurfaceNotFound) and not isinstance(
                    exc.__cause__, (NoSuchElementException, TimeoutException)
                ):
                    raise
                if not self._resume():
                    raise
        try:
            result = getattr(self.element, command)(*args)
        except ElementClickInterceptedException:
            if not self._resume(intercepted=True):
                raise
            try:
                result = getattr(self.element, command)(*args)
            except ElementClickInterceptedException as exc:
                raise PopupBlockedError(f"실행 차단: {self.dismissed} 해제 후 조작 차단") from exc
        if self.dismissed:
            log.warning("팝업 해제 후 동작 완료: %s, %s, 대상=%s",
                        self.dismissed, command, self.value)
        return result

    def click(self):
        return self._run("click")

    def clear(self):
        return self._run("clear")

    def send_keys(self, value):
        return self._run("send_keys", value)
