"""Push notification service — WeChat Work, Feishu, DingDing webhooks."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict

import httpx

from app.utils.db_duckdb import DuckDBManager

logger = logging.getLogger(__name__)


class NotificationService:
    """Send signal notifications via webhook channels."""

    @staticmethod
    def send(
        sim_strategy_id: int,
        signal_type: str,
        signal_time: str,
        content: str,
        channel_config: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Send notification to configured channel and log to DuckDB."""
        channel = channel_config.get("type", "")
        result = {"status": "failed", "response": ""}

        try:
            if channel == "wechat":
                result = NotificationService._send_wechat(channel_config, content)
            elif channel == "feishu":
                result = NotificationService._send_feishu(channel_config, content)
            elif channel == "dingding":
                result = NotificationService._send_dingding(channel_config, content)
            else:
                result = {"status": "failed", "response": f"Unknown channel: {channel}"}
        except Exception as exc:
            logger.warning("Notification send failed: %s", exc)
            result = {"status": "failed", "response": str(exc)[:200]}

        DuckDBManager.execute_insert(
            "INSERT INTO qd_signal_notification "
            "(sim_strategy_id, signal_type, signal_time, notification_channel, "
            "notification_content, notification_status, webhook_response) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [sim_strategy_id, signal_type, signal_time, channel,
             content, result["status"], result.get("response", "")],
        )
        return result

    @staticmethod
    def _send_wechat(config: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Send via WeChat Work webhook."""
        url = config.get("webhook_url", "")
        key = config.get("key", "")
        if not url:
            return {"status": "failed", "response": "Missing webhook_url"}
        full_url = f"{url}?key={key}" if key else url
        payload = {"msgtype": "markdown", "markdown": {"content": content}}
        resp = httpx.post(full_url, json=payload, timeout=10)
        return {"status": "sent" if resp.status_code == 200 else "failed", "response": resp.text[:500]}

    @staticmethod
    def _send_feishu(config: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Send via Feishu webhook."""
        webhook_url = config.get("webhook_url", "")
        if not webhook_url:
            return {"status": "failed", "response": "Missing webhook_url"}
        payload = {"msg_type": "interactive",
                   "card": {"elements": [{"tag": "markdown", "content": content}]}}
        headers = {}
        app_id = config.get("app_id", "")
        app_secret = config.get("app_secret", "")
        if app_id and app_secret:
            try:
                token_resp = httpx.post(
                    "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
                    json={"app_id": app_id, "app_secret": app_secret}, timeout=10,
                )
                token = token_resp.json().get("tenant_access_token", "")
                headers["Authorization"] = f"Bearer {token}"
            except Exception:
                pass
        resp = httpx.post(webhook_url, headers=headers, json=payload, timeout=10)
        return {"status": "sent" if resp.status_code == 200 else "failed", "response": resp.text[:500]}

    @staticmethod
    def _send_dingding(config: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Send via DingDing webhook."""
        webhook_url = config.get("webhook_url", "")
        token = config.get("token", "")
        if not webhook_url:
            return {"status": "failed", "response": "Missing webhook_url"}
        full_url = f"{webhook_url}?access_token={token}" if token else webhook_url
        payload = {"msgtype": "markdown",
                   "markdown": {"title": "Axi Quant Signal", "text": content}}
        resp = httpx.post(full_url, json=payload, timeout=10)
        return {"status": "sent" if resp.status_code == 200 else "failed", "response": resp.text[:500]}

    @staticmethod
    def format_signal_content(
        strategy_name: str, symbol: str, signal_type: str,
        price: float, amount: int, total_value: float,
    ) -> str:
        """Format notification content in Markdown."""
        direction = "买入" if signal_type == "buy_signal" else "卖出"
        return (
            f"**Axi Quant 信号通知**\n\n"
            f"策略：{strategy_name}\n\n"
            f"标的：{symbol}\n\n"
            f"信号：{direction}\n\n"
            f"模拟价格：{price:,.2f}\n\n"
            f"模拟数量：{amount}\n\n"
            f"当前模拟净值：{total_value:,.2f}"
        )