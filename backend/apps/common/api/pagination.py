"""Cursor pagination with the documented envelope (docs/API.md §4, §5)."""

from urllib.parse import parse_qs, urlparse

from rest_framework.pagination import CursorPagination
from rest_framework.response import Response


class CursorEnvelopePagination(CursorPagination):
    page_size = 20
    max_page_size = 50
    page_size_query_param = "limit"
    ordering = "-created_at"

    def _cursor_of(self, link: str | None) -> str | None:
        if not link:
            return None
        values = parse_qs(urlparse(link).query).get(self.cursor_query_param)
        return values[0] if values else None

    def get_paginated_response(self, data) -> Response:
        next_cursor = self._cursor_of(self.get_next_link())
        return Response(
            {
                "data": data,
                "meta": {
                    "next_cursor": next_cursor,
                    "has_more": next_cursor is not None,
                    "limit": self.page_size,
                },
            }
        )

    def get_paginated_response_schema(self, schema):
        return {
            "type": "object",
            "required": ["data", "meta"],
            "properties": {
                "data": schema,
                "meta": {
                    "type": "object",
                    "required": ["next_cursor", "has_more", "limit"],
                    "properties": {
                        "next_cursor": {"type": "string", "nullable": True},
                        "has_more": {"type": "boolean"},
                        "limit": {"type": "integer", "example": 20},
                    },
                },
            },
        }
