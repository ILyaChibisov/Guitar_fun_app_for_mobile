# buildozer.spec

[app]

# --- ОСНОВНЫЕ НАСТРОЙКИ ---
title = GuitarFans
package.name = guitarfans
package.domain = com.guitarfans
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,otf,txt,json,xml
source.include_patterns = chords/**, data/**, android_res/**, assets/**, fonts/**, **/*.py

# --- ИКОНКА И ЭКРАН ЗАГРУЗКИ ПРИЛОЖЕНИЯ ---
icon.filename = android_res/drawable/icon.png
presplash.filename = assets/presplash.png
android.presplash_color = #121212

source.exclude_patterns = **/__pycache__, **/*.pyc, .venv, .git, test_*.py, check_*.py, create_icons.py, prepare_icons.py

version = 1.0.3
version.code = 3
orientation = portrait

# --- ЗАВИСИМОСТИ ---
requirements = python3,kivy==2.3.1,kivymd==1.2.0,requests,pillow,plyer,openssl,pyopenssl,asynckivy,asyncgui,certifi,urllib3

# --- ПРАВА ---
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE,RECORD_AUDIO,MODIFY_AUDIO_SETTINGS
android.api = 33
android.minapi = 24
android.enable_androidx = True
android.accept_sdk_license = True
android.launch_mode = singleTask
android.release_artifact = apk

# --- СТАБИЛЬНЫЕ ВЕРСИИ GRADLE И AGP ---
android.gradle_plugin_version = 8.2.2
android.gradle_version = 8.2.2
android.gradle_repository_threads = 4

# --- АРХИТЕКТУРА ---
android.archs = arm64-v8a

# --- ОТЛАДКА ---
fullscreen = 0
log_level = 2

[buildozer]
log_level = 2
warn_on_root = 1
