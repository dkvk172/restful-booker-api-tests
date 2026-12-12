"""测试数据清理注册表：登记 → 逆序删除 → 容错。"""


class CleanupRegistry:
    def __init__(self, booking_api, token, log):
        self._api = booking_api
        self._token = token
        self._log = log
        self._pending = []
        self._seen = set()

    def add_booking(self, booking_id, label=""):
        """登记一条待删预订。要求：同一 id 登记两次只删一次。"""
        if not booking_id:
            raise ValueError(f"登记了空的 booking_id（label={label!r}），检查取 id 的字段名")
        if booking_id in self._seen:
            return
        self._seen.add(booking_id)
        self._pending.append((label, booking_id))

    def run(self):
        """逆序删除全部登记项；任何情况都不向外抛异常。"""
        while self._pending:
            label, booking_id = self._pending.pop()
            try:
                resp = self._api.delete(booking_id, self._token)
                if resp.status_code in (404, 405):
                    self._log.info(f"[cleanup] {label or '-'}  id={booking_id} 已删除")
                elif resp.status_code == 201:
                    self._log.info(f"[cleanup] {label or '-'}  id={booking_id} 已清理")
                elif resp.status_code == 403:
                    self._log.error("[cleanup] 认证失败，token 可能已失效，数据未清理")
                else:
                    self._log.error(
                        f"[cleanup] {label or '-'} id={booking_id}删除失败 status={resp.status_code}"
                    )
            except Exception as exc:
                self._log.error(f"[cleanup] {label or '-'}  id={booking_id}异常:{exc!r}")
