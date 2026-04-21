import logging

_is_logging_configured = False


def configure_logging(debug: bool = False) -> None:
	global _is_logging_configured

	if _is_logging_configured:
		return

	level = logging.DEBUG if debug else logging.INFO
	logging.basicConfig(
		level=level,
		format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
	)
	_is_logging_configured = True


def get_logger(name: str) -> logging.Logger:
	return logging.getLogger(name)
