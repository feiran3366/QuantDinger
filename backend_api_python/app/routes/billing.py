"""
Billing APIs - 会员套餐

- 套餐金额/积分从系统设置（.env）读取
- USDT 链上支付已移除；会员开通暂仅支持管理员手动操作
"""

from flask import Blueprint, jsonify, g

from app.utils.auth import login_required
from app.utils.logger import get_logger
from app.services.billing_service import get_billing_service

logger = get_logger(__name__)

billing_bp = Blueprint("billing", __name__)


@billing_bp.route("/plans", methods=["GET"])
@login_required
def get_membership_plans():
    """Get membership plan configuration + current user's billing snapshot."""
    try:
        user_id = getattr(g, "user_id", None)
        svc = get_billing_service()
        plans = svc.get_membership_plans()
        billing_info = svc.get_user_billing_info(user_id) if user_id else {}
        return jsonify({"code": 1, "msg": "success", "data": {"plans": plans, "billing": billing_info}})
    except Exception as e:
        logger.error(f"get_membership_plans failed: {e}", exc_info=True)
        return jsonify({"code": 0, "msg": str(e), "data": None}), 500


@billing_bp.route("/purchase", methods=["POST"])
@login_required
def purchase_membership():
    """
    Legacy mock checkout (disabled). Admin-only manual activation is the
    current path for membership changes.
    """
    return jsonify(
        {
            "code": 0,
            "msg": "mock_purchase_disabled",
            "data": {"hint": "Membership changes require admin action."},
        }
    ), 403