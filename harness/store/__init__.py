"""Kho dữ liệu SQLite. Mỗi nhóm bảng nằm ở một file riêng."""

from harness.store.base import BaseStore
from harness.store.drafts import DraftsMixin
from harness.store.ke_hoach import KeHoachMixin
from harness.store.posts import PostsMixin
from harness.store.thu_vien import ThuVienMixin
from harness.store.workflows import WorkflowsMixin
from harness.store.theo_doi import TheoDoiMixin


class PostStore(PostsMixin, ThuVienMixin, DraftsMixin, WorkflowsMixin, TheoDoiMixin, KeHoachMixin, BaseStore):
    pass
