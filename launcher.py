from dragon_companion.__main__ import main

if __name__ == "__main__":
    try:
        raise SystemExit(main() or 0)
    except Exception:
        import logging
        logging.exception("Application startup failed")
        raise
