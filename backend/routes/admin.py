# backend/routes/admin.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from models import User, Message, Group, AuditLog, LoginHistory
from extensions import db
from services.user_service import UserService
from functools import wraps
import logging

admin_bp = Blueprint('admin', __name__)
logger = logging.getLogger(__name__)

def admin_required(f):
    """
    Decorator to check if user is admin
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = get_jwt_identity()
        user = User.query.get(user_id)
        if not user or not user.is_admin:
            return jsonify({'error': 'Admin privileges required'}), 403
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@admin_required
def get_users():
    """
    Get all users (admin only)
    ---
    tags:
      - Admin
    parameters:
      - name: page
        in: query
        type: integer
        default: 1
      - name: per_page
        in: query
        type: integer
        default: 20
      - name: search
        in: query
        type: string
    responses:
      200:
        description: Users retrieved
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 20, type=int), 100)
        search = request.args.get('search')
        
        query = User.query
        
        if search:
            query = query.filter(
                User.username.ilike(f'%{search}%') |
                User.email.ilike(f'%{search}%') |
                User.full_name.ilike(f'%{search}%')
            )
        
        pagination = query.order_by(User.created_at.desc()).paginate(
            page=page, per_page=per_page
        )
        
        return jsonify({
            'users': [u.to_dict(include_private=True) for u in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }), 200
        
    except Exception as e:
        logger.error(f"Get users error: {str(e)}")
        return jsonify({'error': 'Failed to get users'}), 500

@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
@admin_required
def update_user(user_id):
    """
    Update user (admin only)
    ---
    tags:
      - Admin
    parameters:
      - name: user_id
        in: path
        required: true
        type: integer
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            is_active:
              type: boolean
            is_suspended:
              type: boolean
            is_admin:
              type: boolean
            full_name:
              type: string
    responses:
      200:
        description: User updated successfully
    """
    try:
        data = request.get_json()
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Prevent admin from removing own admin privileges
        if user_id == get_jwt_identity() and data.get('is_admin') == False:
            return jsonify({'error': 'Cannot remove your own admin privileges'}), 400
        
        # Update fields
        if 'is_active' in data:
            user.is_active = data['is_active']
        if 'is_suspended' in data:
            user.is_suspended = data['is_suspended']
        if 'is_admin' in data:
            user.is_admin = data['is_admin']
        if 'full_name' in data:
            user.full_name = data['full_name']
        
        db.session.commit()
        
        # Log action
        AuditLog.log_action(
            user_id=get_jwt_identity(),
            action='admin_update_user',
            resource_type='user',
            resource_id=user_id,
            details=data
        )
        
        return jsonify({
            'message': 'User updated successfully',
            'user': user.to_dict(include_private=True)
        }), 200
        
    except Exception as e:
        logger.error(f"Update user error: {str(e)}")
        db.session.rollback()
        return jsonify({'error': 'Failed to update user'}), 500

@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_user(user_id):
    """
    Delete user (admin only)
    ---
    tags:
      - Admin
    parameters:
      - name: user_id
        in: path
        required: true
        type: integer
    responses:
      200:
        description: User deleted successfully
    """
    try:
        current_user_id = get_jwt_identity()
        
        if user_id == current_user_id:
            return jsonify({'error': 'Cannot delete yourself'}), 400
        
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        db.session.delete(user)
        db.session.commit()
        
        AuditLog.log_action(
            user_id=current_user_id,
            action='admin_delete_user',
            resource_type='user',
            resource_id=user_id
        )
        
        return jsonify({'message': 'User deleted successfully'}), 200
        
    except Exception as e:
        logger.error(f"Delete user error: {str(e)}")
        db.session.rollback()
        return jsonify({'error': 'Failed to delete user'}), 500

@admin_bp.route('/statistics', methods=['GET'])
@jwt_required()
@admin_required
def get_statistics():
    """
    Get system statistics (admin only)
    ---
    tags:
      - Admin
    responses:
      200:
        description: Statistics retrieved
    """
    try:
        # User statistics
        total_users = User.query.count()
        active_users = User.query.filter_by(is_active=True).count()
        online_users = User.query.filter_by(online_status='online').count()
        suspended_users = User.query.filter_by(is_suspended=True).count()
        
        # Message statistics
        total_messages = Message.query.count()
        messages_today = Message.query.filter(
            Message.created_at >= db.func.date(db.func.now())
        ).count()
        
        # Group statistics
        total_groups = Group.query.filter_by(is_active=True).count()
        
        # Login statistics
        login_attempts = LoginHistory.query.count()
        failed_logins = LoginHistory.query.filter_by(success=False).count()
        unique_users_logged_in = LoginHistory.query.distinct(LoginHistory.user_id).count()
        
        return jsonify({
            'users': {
                'total': total_users,
                'active': active_users,
                'online': online_users,
                'suspended': suspended_users
            },
            'messages': {
                'total': total_messages,
                'today': messages_today
            },
            'groups': {
                'total': total_groups
            },
            'login': {
                'total_attempts': login_attempts,
                'failed_attempts': failed_logins,
                'unique_users': unique_users_logged_in
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Get statistics error: {str(e)}")
        return jsonify({'error': 'Failed to get statistics'}), 500

@admin_bp.route('/analytics', methods=['GET'])
@jwt_required()
@admin_required
def get_analytics():
    """
    Time-series activity data for dashboard charts (admin only).
    Bucketed in Python rather than with DB-specific date-truncation SQL,
    so this works the same regardless of the underlying database engine.
    ---
    tags:
      - Admin
    parameters:
      - name: days
        in: query
        type: integer
        default: 14
        description: How many days of history to include (max 90)
    responses:
      200:
        description: Analytics retrieved
    """
    try:
        days = min(request.args.get('days', 14, type=int), 90)
        since = datetime.utcnow() - timedelta(days=days - 1)
        since_start = since.replace(hour=0, minute=0, second=0, microsecond=0)

        # Build the date buckets up front so days with zero activity still
        # show up as 0 instead of being missing from the series entirely
        # (which would otherwise make a line chart's x-axis gap oddly).
        date_keys = [(since_start + timedelta(days=i)).date().isoformat() for i in range(days)]
        messages_by_day = {d: 0 for d in date_keys}
        signups_by_day = {d: 0 for d in date_keys}

        messages = Message.query.filter(
            Message.created_at >= since_start, Message.is_deleted == False
        ).all()
        for m in messages:
            key = m.created_at.date().isoformat()
            if key in messages_by_day:
                messages_by_day[key] += 1

        signups = User.query.filter(User.created_at >= since_start).all()
        for u in signups:
            key = u.created_at.date().isoformat()
            if key in signups_by_day:
                signups_by_day[key] += 1

        user_status_breakdown = {
            'active': User.query.filter_by(is_active=True, is_suspended=False).count(),
            'suspended': User.query.filter_by(is_suspended=True).count(),
            'inactive': User.query.filter_by(is_active=False).count(),
        }

        message_type_breakdown = {}
        for message_type, count in db.session.query(
            Message.message_type, db.func.count(Message.id)
        ).filter(Message.is_deleted == False).group_by(Message.message_type).all():
            message_type_breakdown[message_type or 'text'] = count

        return jsonify({
            'messages_per_day': [{'date': d, 'count': messages_by_day[d]} for d in date_keys],
            'signups_per_day': [{'date': d, 'count': signups_by_day[d]} for d in date_keys],
            'user_status_breakdown': user_status_breakdown,
            'message_type_breakdown': message_type_breakdown,
            'login_success_vs_failed': {
                'success': LoginHistory.query.filter_by(success=True).count(),
                'failed': LoginHistory.query.filter_by(success=False).count(),
            }
        }), 200

    except Exception as e:
        logger.error(f"Get analytics error: {str(e)}")
        return jsonify({'error': 'Failed to get analytics'}), 500

@admin_bp.route('/audit-logs', methods=['GET'])
@jwt_required()
@admin_required
def get_audit_logs():
    """
    Get audit logs (admin only)
    ---
    tags:
      - Admin
    parameters:
      - name: page
        in: query
        type: integer
        default: 1
      - name: per_page
        in: query
        type: integer
        default: 50
      - name: user_id
        in: query
        type: integer
      - name: action
        in: query
        type: string
    responses:
      200:
        description: Audit logs retrieved
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = min(request.args.get('per_page', 50, type=int), 100)
        user_id = request.args.get('user_id', type=int)
        action = request.args.get('action')
        
        query = AuditLog.query
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        if action:
            query = query.filter_by(action=action)
        
        pagination = query.order_by(AuditLog.created_at.desc()).paginate(
            page=page, per_page=per_page
        )
        
        return jsonify({
            'logs': [log.to_dict() for log in pagination.items],
            'total': pagination.total,
            'page': page,
            'per_page': per_page,
            'pages': pagination.pages
        }), 200
        
    except Exception as e:
        logger.error(f"Get audit logs error: {str(e)}")
        return jsonify({'error': 'Failed to get audit logs'}), 500

@admin_bp.route('/system-status', methods=['GET'])
@jwt_required()
@admin_required
def get_system_status():
    """
    Get system status (admin only)
    ---
    tags:
      - Admin
    responses:
      200:
        description: System status retrieved
    """
    try:
        # Database status
        db_status = 'connected'
        try:
            db.session.execute(db.text('SELECT 1'))
        except Exception:
            db_status = 'disconnected'
        
        # Get recent errors
        recent_errors = AuditLog.query.filter_by(status='failure').order_by(
            AuditLog.created_at.desc()
        ).limit(10).all()
        
        return jsonify({
            'database': db_status,
            'timestamp': datetime.utcnow().isoformat(),
            'recent_errors': [error.to_dict() for error in recent_errors],
            'server_time': datetime.utcnow().isoformat()
        }), 200
        
    except Exception as e:
        logger.error(f"Get system status error: {str(e)}")
        return jsonify({'error': 'Failed to get system status'}), 500