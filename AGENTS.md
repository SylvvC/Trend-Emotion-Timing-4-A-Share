# Repository Guidelines

## Project Structure & Module Organization
- `core/`: Trading logic (framework, indicators, analyzer, config, main).
- `services/`: Real-time data, websockets, dashboards, alerts.
- `backtest/`: Backtesting engine, reports, plots.
- `analysis/`: Research scripts for signal/threshold analysis.
- `tests/`: Pytest suite (`test_*.py`).
- `scripts/`: Launch helpers (Windows `.bat`, Linux `.sh`).
- `docs/` and `assets/`: Guides and reference materials.

## Build, Test, and Development Commands
- Create env (Windows): `python -m venv .venv && .venv\Scripts\activate`
- Create env (Linux/macOS): `python -m venv .venv && source .venv/bin/activate`
- Install deps: `pip install -r requirements.txt`
- Run all tests: `pytest -q`
- Run single test: `pytest tests/test_trading.py -q -k scenario`
- Start services (Win): `scripts\start_tet_services.bat`
- Start services (Linux): `bash scripts/start_tet_services.sh`
- Example runs: `python core/main.py`, `python backtest/signal_backtester.py`

## Coding Style & Naming Conventions
- Python 3.10+; 4-space indent; ~100 char lines.
- Files/modules `snake_case.py`; functions/vars `snake_case`; classes `PascalCase`; constants `UPPER_SNAKE`.
- Use type hints; keep functions small; order imports stdlib > third-party > local.
- Prefer Black + isort + Ruff/Flake8; keep consistent across PRs.

## Testing Guidelines
- Use pytest; tests in `tests/` as `test_*.py` mirroring modules.
- Cover new logic, edge cases, numerical stability; mock network/exchange/Telegram I/O.

## Commit & Pull Request Guidelines
- Conventional commits: `feat:`, `fix:`, `docs:`, `refactor:`, `perf:`, `test:`, `chore:`.
- Imperative subject; add body for behavior changes.
- PRs: clear description, linked issues, validation steps, screenshots for plots (`backtest/plots/`). Ensure `pytest -q` passes.

## Security & Configuration Tips
- Copy `.env.example` to `.env`; never commit secrets; use least-privilege API keys.
- Review `docs/telegram_alert_setup.md` and `docs/dingtalk_setup_guide.md` before enabling alerts.
- Handle rate limits and reconnection/backoff in `services/` websocket clients.

## Architecture Overview (Quick)
- `core/` powers `services/` (real-time) and `backtest/` (offline). Keep strategy logic in `core/` to avoid duplication.

