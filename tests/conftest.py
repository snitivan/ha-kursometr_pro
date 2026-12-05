"""Общая конфигурация тестов.

Тесты не используют HA test harness и не ходят в сеть (HTTP-вызовы
подменяются fake-сессией / monkeypatch). Благодаря tests/__init__.py
pytest добавляет корень проекта в sys.path, и пакет импортируется как
custom_components.kursometr_cbr.
"""
