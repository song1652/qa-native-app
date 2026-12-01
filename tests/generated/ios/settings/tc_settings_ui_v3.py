"""
tc_ios_settings_ui_v3.py — Ios | iOS Settings UI 검증 v3
자동 생성: Capture Studio (2026-09-12 19:35)
"""
import json, subprocess, shutil, os
import time as _time
from pathlib import Path
from scripts.popup_runtime import ActionTarget
from appium import webdriver
from appium.options.ios.xcuitest.base import XCUITestOptions
from appium.webdriver.common.appiumby import AppiumBy
from scripts.generated_runtime import (
    CAPTURE_TEMPLATE_VERSION, appium_capabilities, find_with_wait,
    reset_to_start, select_device,
)

CONFIG_DIR = (Path(__file__).resolve().parent / "../../../.." / "config").resolve()
APPIUM_URL  = "http://localhost:4723"
PLATFORM_MODE = "simulator"
APP_ID = "com.apple.Preferences"

def _load_json(p): return json.loads(Path(p).read_text(encoding='utf-8'))

def _build_driver():
    caps = appium_capabilities(select_device(CONFIG_DIR / 'devices.json', 'ios', PLATFORM_MODE))
    caps['platformName'] = 'iOS'
    caps.pop('app', None)  # 설치된 앱 사용
    caps['bundleId'] = APP_ID
    opts = XCUITestOptions().load_capabilities(caps)
    return webdriver.Remote(APPIUM_URL, options=opts)


class TestTcIosSettingsUiV3:
    """Capture Studio — iOS Settings UI 검증 v3"""

    def setup_method(self):
        self.driver = _build_driver()
        reset_to_start(self.driver, 'ios', APP_ID)

    def teardown_method(self):
        if hasattr(self, 'driver') and self.driver:
            self.driver.quit()

    def _el(self, strategy, value):
        by_map = {
            'id': AppiumBy.ID, 'xpath': AppiumBy.XPATH,
            'accessibility id': AppiumBy.ACCESSIBILITY_ID,
            'class name': AppiumBy.CLASS_NAME,
            'AppiumBy.ID': AppiumBy.ID, 'AppiumBy.XPATH': AppiumBy.XPATH,
            'AppiumBy.ACCESSIBILITY_ID': AppiumBy.ACCESSIBILITY_ID,
            'AppiumBy.CLASS_NAME': AppiumBy.CLASS_NAME,
        }
        return find_with_wait(self.driver, by_map.get(strategy, AppiumBy.XPATH), value)

    def _ios_find(self, by, label):
        """iOS: 요소가 화면 밖에 있으면 mobile:scroll로 자동 스크롤 후 탭."""
        from selenium.common.exceptions import NoSuchElementException
        try:
            return self.driver.find_element(by, label)
        except NoSuchElementException:
            # 화면 밖 → mobile:scroll로 요소까지 스크롤
            self.driver.execute_script('mobile: scroll',
                {'direction': 'down', 'predicateString': f'label == "{label}"'})
            _time.sleep(0.5)
            return self.driver.find_element(by, label)

    def test_tc_ios_settings_ui_v3(self):
        """단계별 동작 및 검증"""
        # Step 1: '스크린 타임' 탭 (화면 밖이면 mobile:scroll 자동 스크롤)
        ActionTarget(self.driver, self._ios_find, AppiumBy.ACCESSIBILITY_ID, '스크린 타임').click()
        _time.sleep(1.5)  # 화면 전환 대기
        # Step 2: '스크린 타임' 화면 진입 확인
        _found_text = False
        for _retry_i in range(5):
            _src = self.driver.page_source
            if '스크린 타임' in _src:
                _found_text = True; break
            _time.sleep(1.0)
        assert _found_text, "페이지 소스에서 '스크린 타임' 없음"
        # Step 3: 이전 화면 복귀
        self.driver.back()
        _time.sleep(1.0)  # 화면 복귀 대기
