import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).parents[2] / "scripts" / "02_generate.py"
spec = importlib.util.spec_from_file_location("generate_script", SCRIPT)
generate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate)


def test_generated_test_uses_native_first_hybrid_runtime(monkeypatch):
    monkeypatch.setattr(generate, "load_registry", lambda: {
        "targets": {
            "login.username": {
                "android": {
                    "surface": "auto",
                    "strategy": "ID",
                    "value": "app:id/username",
                    "webview": {"strategy": "label", "value": "아이디"},
                }
            }
        }
    })
    metadata = {
        "tc_number": "001", "tc_slug": "login", "title": "로그인",
        "precondition": "", "tc_blocks": [{
            "function_name": "test_login", "steps": ["username 필드를 확인한다"],
            "expected": "username", "selectors": {"username": "app:id/username"},
        }],
    }
    source = generate.generate_test_file(metadata, "android")
    assert "HybridSession(self.driver)" in source
    assert "'surface': 'auto'" in source
    assert "'strategy': 'label'" in source
    assert "self._find(AppiumBy.ID, SEL_USERNAME)" in source
    compile(source, "generated_test.py", "exec")


def test_generated_action_can_recover_but_expected_remains_an_observation():
    from unittest.mock import Mock

    block = dict(function_name="test_next", steps=["next 버튼을 탭한다"],
                 expected="next", selectors={"next": "fixture:id/next"})
    method = generate._build_test_method(block, "001", 0, "android")
    source = "class Case:\n" + method
    from appium.webdriver.common.appiumby import AppiumBy
    namespace = {"AppiumBy": AppiumBy, "SEL_NEXT": "fixture:id/next"}
    exec(compile(source, "generated_test.py", "exec"), namespace)
    case = namespace["Case"]()
    case._action, case._find = Mock(), Mock()
    case._find.return_value.is_displayed.return_value = False
    import pytest
    with pytest.raises(AssertionError):
        case.test_next()
    case._action.return_value.click.assert_called_once()
    case._find.assert_called_once_with(AppiumBy.ID, "fixture:id/next")
