"""Bound source response bytes before HTML/image parsing, including decompression."""
import re
import time
import zlib

import httpx


class SourceResponseError(ValueError):
    pass


class _Body:
    def __init__(self, response: httpx.Response, limit: int, deadline: float):
        self.limit, self.deadline, self.wire_bytes = limit, deadline, 0
        self.body = bytearray()
        length = response.headers.get("content-length")
        if length is not None and (not re.fullmatch(r"[0-9]{1,20}", length) or int(length) > limit):
            raise SourceResponseError("source_body_exceeds_limit")
        self.preloaded = response.is_stream_consumed
        encoding = response.headers.get("content-encoding", "identity").strip().lower()
        if encoding not in {"identity", "gzip", "deflate"}:
            raise SourceResponseError("unsupported_source_encoding")
        self.decoder = (zlib.decompressobj(31 if encoding == "gzip" else 15)
                        if encoding != "identity" and not self.preloaded else None)

    def add(self, chunk: bytes):
        if time.monotonic() > self.deadline:
            raise SourceResponseError("source_body_deadline")
        self.wire_bytes += len(chunk)
        if self.wire_bytes > self.limit:
            raise SourceResponseError("source_body_exceeds_limit")
        try:
            # max_length prevents a tiny compressed chunk allocating an enormous output.
            decoded = self.decoder.decompress(chunk, self.limit - len(self.body) + 1) if self.decoder else chunk
        except zlib.error as error:
            raise SourceResponseError("invalid_source_encoding") from error
        if len(self.body) + len(decoded) > self.limit:
            raise SourceResponseError("source_body_exceeds_limit")
        self.body.extend(decoded)

    def finish(self) -> bytes:
        if time.monotonic() > self.deadline:
            raise SourceResponseError("source_body_deadline")
        if self.decoder and (not self.decoder.eof or self.decoder.unused_data):
            raise SourceResponseError("invalid_source_encoding")
        return bytes(self.body)


def read_source(response: httpx.Response, *, limit: int, deadline: float) -> bytes:
    body = _Body(response, limit, deadline)
    # Don't buffer to a minimum chunk size: a slow-drip peer could otherwise
    # prevent the deadline check from running while satisfying each socket read.
    chunks = [response.content] if body.preloaded else response.iter_raw()
    for chunk in chunks:
        body.add(chunk)
    return body.finish()


async def read_source_async(response: httpx.Response, *, limit: int, deadline: float) -> bytes:
    body = _Body(response, limit, deadline)
    if body.preloaded:
        body.add(response.content)
    else:
        async for chunk in response.aiter_raw():
            body.add(chunk)
    return body.finish()
