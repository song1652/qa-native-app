import logging
from unittest.mock import Mock

import pytest
from selenium.common.exceptions import (
    ElementClickInterceptedException, NoSuchElementException, TimeoutException,
)

from scripts import popup_runtime as runtime


@pytest.fixture
def scene(monkeypatch):
    rule = dict(name="안내", platform="android", app="com.example",
                popup=["id", "tip"], close=["id", "dismiss"], blocked_targets=[["id", "field"]])
    driver = Mock(current_context="NATIVE_APP", current_package="com.example",
                  capabilities={"platformName": "Android"})
    root, close, target = Mock(), Mock(), Mock()
    driver.find_elements.side_effect = [[root], []]
    root.find_elements.return_value = [close]
    monkeypatch.setattr(runtime, "load_registry", lambda: {"popup_rules": [rule]})
    find = Mock(return_value=target)
    action = runtime.ActionTarget(driver, find, "id", "field")
    return action, driver, rule, root, close, target


def test_unblocked_step_never_seeks_popup(scene):
    action, driver, _, _, _, target = scene
    action.click()
    driver.find_elements.assert_not_called()
    target.click.assert_called_once()


@pytest.mark.parametrize("platform", ["android", "ios"])
def test_missing_target_recovers_in_same_session(scene, caplog, platform):
    action, driver, rule, root, close, target = scene
    driver.capabilities["platformName"] = rule["platform"] = platform
    driver.execute_script.return_value = {"bundleId": rule["app"]}
    action.find.side_effect = [TimeoutException(), target]
    with caplog.at_level(logging.WARNING):
        action.clear()
        action.send_keys("value")
    assert [c.args for c in action.find.call_args_list] == [("id", "field")] * 2
    root.find_elements.assert_called_once_with("id", "dismiss")
    close.click.assert_called_once()
    target.clear.assert_called_once()
    target.send_keys.assert_called_once_with("value")
    assert "동작 완료" in caplog.text
    assert "value" not in caplog.text


def test_explicit_interception_can_retry_click_once(scene):
    action, _, _, _, close, target = scene
    target.click.side_effect = [ElementClickInterceptedException(), None]
    action.click()
    close.click.assert_called_once()
    assert target.click.call_count == 2


@pytest.mark.parametrize("condition", ["unknown_popup", "wrong_app", "other_target", "webview"])
def test_unrelated_popup_preserves_original_failure(scene, condition):
    action, driver, rule, _, close, _ = scene
    if condition == "unknown_popup":
        driver.find_elements.side_effect = [[]]
    elif condition == "wrong_app":
        driver.current_package = "different.app"
    elif condition == "other_target":
        rule["blocked_targets"] = [["id", "other"]]
    else:
        driver.current_context = "WEBVIEW_app"
    action.find.side_effect = NoSuchElementException()
    with pytest.raises(NoSuchElementException):
        action.click()
    close.click.assert_not_called()


@pytest.mark.parametrize("condition", ["two_popups", "two_buttons", "disabled", "no_button"])
def test_ambiguous_dismissal_stops(scene, condition):
    action, driver, _, root, close, _ = scene
    if condition == "two_popups":
        driver.find_elements.side_effect = [[root, root]]
    elif condition == "two_buttons":
        root.find_elements.return_value = [close, close]
    elif condition == "no_button":
        root.find_elements.return_value = []
    else:
        close.is_enabled.return_value = False
    action.find.side_effect = TimeoutException()
    with pytest.raises(runtime.PopupBlockedError):
        action.click()
    close.click.assert_not_called()


def test_popup_gone_but_target_missing_stops(scene):
    action, _, _, _, close, _ = scene
    action.find.side_effect = TimeoutException()
    with pytest.raises(runtime.PopupBlockedError, match="원래 대상 없음"):
        action.click()
    close.click.assert_called_once()


def test_command_with_unknown_outcome_is_never_replayed(scene):
    action, driver, _, _, _, target = scene
    target.send_keys.side_effect = TimeoutException()
    with pytest.raises(TimeoutException):
        action.send_keys("one")
    target.send_keys.assert_called_once_with("one")
    driver.find_elements.assert_not_called()


def test_popup_only_rule_requires_explicit_interception(scene):
    action, driver, rule, _, close, target = scene
    del rule["blocked_targets"]
    action.find.side_effect = [NoSuchElementException(), target, target]
    with pytest.raises(NoSuchElementException):
        action.click()
    driver.find_elements.assert_not_called()
    target.click.side_effect = [ElementClickInterceptedException(), None]
    action.click()
    close.click.assert_called_once()


def test_popup_still_visible_never_replays_action(scene, monkeypatch):
    action, driver, _, root, close, target = scene
    driver.find_elements.side_effect = None
    driver.find_elements.return_value = [root]
    wait = runtime.WebDriverWait
    monkeypatch.setattr(runtime, "WebDriverWait", lambda d, t, **kw: wait(d, 0, **kw))
    action.find.side_effect = NoSuchElementException()
    with pytest.raises(runtime.PopupBlockedError, match="팝업이 남아"):
        action.click()
    close.click.assert_called_once()
    target.click.assert_not_called()
