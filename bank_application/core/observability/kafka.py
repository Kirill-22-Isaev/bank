from opentelemetry import propagate
from opentelemetry.context import Context


def build_kafka_header(request_id: str | None = None) -> list[tuple[str, bytes]]:
    carrier: dict[str, str] = {}

    propagate.inject(carrier)

    headers = [(key, value.encode("utf-8")) for key, value in carrier.items()]

    if request_id is not None:
        headers.append(("x-request-id", request_id.encode("utf-8")))

    return headers


def extract_kafka_headers(
    headers: list[tuple[str, bytes | None]] | None,
) -> tuple[Context, str | None]:
    carrier: dict[str, str] = {}
    request_id: str | None = None

    for key, value in headers or []:
        if value is None:
            continue

        decoded_value = value.decode("utf-8")

        if key.lower() == "x-request-id":
            request_id = decoded_value
        else:
            carrier[key] = decoded_value

    context = propagate.extract(carrier)

    return context, request_id
