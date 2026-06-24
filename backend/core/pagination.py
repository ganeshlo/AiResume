"""Pagination class returning the standard envelope (see docs/04-api-architecture.md).

We expose **both** the DRF-standard keys (`results`, `count`, `next`, `previous`)
that the SPA reads, and a richer `pagination` block for clients that want it.
"""
from __future__ import annotations

from collections import OrderedDict

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data) -> Response:
        return Response(
            OrderedDict(
                # DRF-compatible keys (what the SPA expects)
                count=self.page.paginator.count,
                next=self.get_next_link(),
                previous=self.get_previous_link(),
                results=data,
                # Extra envelope for richer clients
                pagination=OrderedDict(
                    page=self.page.number,
                    page_size=self.page.paginator.per_page,
                    total_pages=self.page.paginator.num_pages,
                    total_count=self.page.paginator.count,
                ),
            )
        )
