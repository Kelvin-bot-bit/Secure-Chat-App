# backend/models/audit.py
from datetime import datetime, timedelta
from extensions import db
from sqlalchemy import Enum, Index, JSON
import json

class UserSession(db.Model):
    __tablename__ = 'user_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    access_token = db.Column(db.String(500), nullable=False)
    refresh_token = db.Column(db.String(500), nullable=False)
    device_info = db.Column(db.String(255))
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_sessions', 'user_id'),
        Index('idx_expires_at', 'expires_at'),
        Index('idx_is_active', 'is_active'),
        Index('idx_user_active', 'user_id', 'is_active'),
    )
    
    def revoke(self):
        """Revoke the session"""
        self.is_active = False
        db.session.commit()
    
    def is_expired(self):
        """Check if session is expired"""
        return datetime.utcnow() > self.expires_at
    
    def extend_session(self, hours=24):
        """Extend session expiration"""
        self.expires_at = datetime.utcnow() + timedelta(hours=hours)
        db.session.commit()
    
    @classmethod
    def cleanup_expired_sessions(cls):
        """Clean up expired sessions"""
        expired = cls.query.filter(
            cls.expires_at < datetime.utcnow(),
            cls.is_active == True
        ).all()
        for session in expired:
            session.is_active = False
        db.session.commit()
        return len(expired)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'device_info': self.device_info,
            'ip_address': self.ip_address,
            'is_active': self.is_active,
            'expires_at': self.expires_at.isoformat(),
            'created_at': self.created_at.isoformat()
        }


class LoginHistory(db.Model):
    __tablename__ = 'login_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    login_time = db.Column(db.DateTime, default=datetime.utcnow)
    logout_time = db.Column(db.DateTime)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    device_type = db.Column(db.String(50))
    location = db.Column(db.String(255))
    success = db.Column(db.Boolean, default=True)
    failure_reason = db.Column(db.String(255))
    
    __table_args__ = (
        Index('idx_user_login', 'user_id'),
        Index('idx_login_time', 'login_time'),
        Index('idx_success', 'success'),
        Index('idx_user_time', 'user_id', 'login_time'),
    )
    
    def logout(self):
        """Record logout time"""
        self.logout_time = datetime.utcnow()
        db.session.commit()
    
    @classmethod
    def get_recent_attempts(cls, user_id, hours=24):
        """Get recent login attempts for a user"""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        return cls.query.filter(
            cls.user_id == user_id,
            cls.login_time >= cutoff
        ).order_by(cls.login_time.desc()).all()
    
    @classmethod
    def count_failed_attempts(cls, user_id, minutes=15):
        """Count failed login attempts in the last X minutes"""
        cutoff = datetime.utcnow() - timedelta(minutes=minutes)
        return cls.query.filter(
            cls.user_id == user_id,
            cls.success == False,
            cls.login_time >= cutoff
        ).count()
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'login_time': self.login_time.isoformat(),
            'logout_time': self.logout_time.isoformat() if self.logout_time else None,
            'ip_address': self.ip_address,
            'device_type': self.device_type,
            'location': self.location,
            'success': self.success,
            'failure_reason': self.failure_reason
        }


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    action = db.Column(db.String(100), nullable=False)
    resource_type = db.Column(db.String(50))
    resource_id = db.Column(db.Integer)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    details = db.Column(JSON)
    status = db.Column(Enum('success', 'failure'), default='success')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_user_audit', 'user_id'),
        Index('idx_action', 'action'),
        Index('idx_created_at', 'created_at'),
        Index('idx_status', 'status'),
        Index('idx_audit_logs_timestamp', 'created_at'),
        Index('idx_user_action', 'user_id', 'action'),
    )
    
    @classmethod
    def log_action(cls, user_id, action, resource_type=None, resource_id=None, 
                   ip_address=None, user_agent=None, details=None, status='success'):
        """Helper method to create an audit log entry"""
        log = cls(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=json.dumps(details) if details else None,
            status=status
        )
        db.session.add(log)
        db.session.commit()
        return log
    
    @classmethod
    def get_user_audit_trail(cls, user_id, limit=100):
        """Get audit trail for a user"""
        return cls.query.filter_by(
            user_id=user_id
        ).order_by(
            cls.created_at.desc()
        ).limit(limit).all()
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'action': self.action,
            'resource_type': self.resource_type,
            'resource_id': self.resource_id,
            'ip_address': self.ip_address,
            'details': self.details,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


class ArchivedChat(db.Model):
    __tablename__ = 'archived_chats'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    chat_id = db.Column(db.Integer, nullable=False)
    chat_type = db.Column(Enum('user', 'group'), nullable=False)
    archived_at = db.Column(db.DateTime, default=datetime.utcnow)
    unarchive_at = db.Column(db.DateTime)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'chat_id', 'chat_type', name='unique_archive'),
        Index('idx_user_archives', 'user_id'),
        Index('idx_chat_archive', 'chat_id', 'chat_type'),
    )
    
    def unarchive(self):
        """Unarchive the chat"""
        db.session.delete(self)
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'chat_id': self.chat_id,
            'chat_type': self.chat_type,
            'archived_at': self.archived_at.isoformat()
        }


class PinnedChat(db.Model):
    __tablename__ = 'pinned_chats'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    chat_id = db.Column(db.Integer, nullable=False)
    chat_type = db.Column(Enum('user', 'group'), nullable=False)
    pinned_at = db.Column(db.DateTime, default=datetime.utcnow)
    order_index = db.Column(db.Integer, default=0)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'chat_id', 'chat_type', name='unique_pin'),
        Index('idx_user_pins', 'user_id'),
        Index('idx_order', 'order_index'),
        Index('idx_chat_pin', 'chat_id', 'chat_type'),
    )
    
    def unpin(self):
        """Unpin the chat"""
        db.session.delete(self)
        db.session.commit()
    
    def update_order(self, new_index):
        """Update pin order"""
        self.order_index = new_index
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'chat_id': self.chat_id,
            'chat_type': self.chat_type,
            'pinned_at': self.pinned_at.isoformat(),
            'order_index': self.order_index
        }


class UserDevice(db.Model):
    __tablename__ = 'user_devices'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    device_id = db.Column(db.String(255), nullable=False)
    device_name = db.Column(db.String(100))
    device_type = db.Column(db.String(50))
    device_public_key = db.Column(db.Text, nullable=False)
    device_encrypted_private_key = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    last_active = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'device_id', name='unique_device'),
        Index('idx_user_devices', 'user_id'),
        Index('idx_is_active', 'is_active'),
        Index('idx_device_id', 'device_id'),
    )
    
    def update_last_active(self):
        """Update last active timestamp"""
        self.last_active = datetime.utcnow()
        db.session.commit()
    
    def revoke(self):
        """Revoke the device"""
        self.is_active = False
        db.session.commit()
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'device_id': self.device_id,
            'device_name': self.device_name,
            'device_type': self.device_type,
            'is_active': self.is_active,
            'last_active': self.last_active.isoformat(),
            'created_at': self.created_at.isoformat()
        }