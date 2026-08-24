# backend/services/auth_service.py
from datetime import datetime, timedelta
from flask_jwt_extended import create_access_token, create_refresh_token, decode_token
from flask_bcrypt import Bcrypt
from models import User, UserSession, LoginHistory, AuditLog
from extensions import db
from .key_management import KeyManagementService
from .crypto_service import CryptoService
import re
import os

class AuthService:
    """Handles authentication and authorization operations"""
    
    bcrypt = Bcrypt()
    
    @staticmethod
    def register_user(username: str, email: str, password: str, full_name: str = None) -> dict:
        """
        Register a new user
        
        Args:
            username: Desired username
            email: User's email
            password: User's password
            full_name: User's full name (optional)
        
        Returns:
            Dictionary with user data or error
        """
        # Validate inputs
        validation = AuthService._validate_registration(username, email, password)
        if validation.get('error'):
            return validation
        
        # Check if username or email already exists
        if User.query.filter_by(username=username.lower()).first():
            return {'error': 'Username already exists'}
        
        if User.query.filter_by(email=email.lower()).first():
            return {'error': 'Email already exists'}
        
        try:
            # Hash password
            password_hash = AuthService.bcrypt.generate_password_hash(password).decode('utf-8')
            
            # Generate RSA key pair
            public_key, private_key = CryptoService.generate_rsa_key_pair()
            
            # Encrypt private key with password
            encrypted_private_key = CryptoService.encrypt_private_key_with_password(
                private_key,
                password
            )
            
            # Auto-verify in development, require verification in production
            is_verified = os.environ.get('FLASK_ENV', 'development') == 'development'
            
            # Create user
            user = User(
                username=username.lower(),
                email=email.lower(),
                password_hash=password_hash,
                full_name=full_name or username,
                public_key=public_key,
                encrypted_private_key=encrypted_private_key,
                is_verified=is_verified,  # Auto-verify in development
                is_active=True
            )
            
            db.session.add(user)
            db.session.commit()
            
            # Log registration
            AuditLog.log_action(
                user_id=user.id,
                action='register',
                resource_type='user',
                resource_id=user.id,
                details={'username': username, 'email': email}
            )
            
            return {
                'success': True,
                'user': user.to_dict(include_private=True)
            }
            
        except Exception as e:
            db.session.rollback()
            return {'error': f'Registration failed: {str(e)}'}
    
    @staticmethod
    def login_user(identifier: str, password: str, ip_address: str = None, user_agent: str = None) -> dict:
        """
        Log in a user
        
        Args:
            identifier: Username or email
            password: User's password
            ip_address: Client IP address
            user_agent: Client user agent
        
        Returns:
            Dictionary with access token and user data or error
        """
        # Check for too many failed attempts
        failed_attempts = LoginHistory.count_failed_attempts(identifier, minutes=15)
        if failed_attempts >= 5:
            return {'error': 'Too many failed attempts. Please try again later.'}
        
        # Find user by username or email
        user = User.query.filter(
            (User.username == identifier.lower()) | 
            (User.email == identifier.lower())
        ).first()
        
        if not user:
            # Log failed attempt
            login_history = LoginHistory(
                user_id=None,
                login_time=datetime.utcnow(),
                ip_address=ip_address,
                user_agent=user_agent,
                success=False,
                failure_reason='User not found'
            )
            db.session.add(login_history)
            db.session.commit()
            return {'error': 'Invalid credentials'}
        
        # Check if user is active
        if not user.is_active:
            return {'error': 'Account is deactivated'}
        
        if user.is_suspended:
            return {'error': 'Account is suspended'}
        
        # Check if email is verified (skip in development)
        if not user.is_verified:
            # Check if we're in development mode
            if os.environ.get('FLASK_ENV', 'development') == 'development':
                # Auto-verify in development
                user.is_verified = True
                db.session.commit()
            else:
                return {'error': 'Please verify your email address first'}
        
        # Verify password
        if not AuthService.bcrypt.check_password_hash(user.password_hash, password):
            # Log failed attempt
            login_history = LoginHistory(
                user_id=user.id,
                login_time=datetime.utcnow(),
                ip_address=ip_address,
                user_agent=user_agent,
                success=False,
                failure_reason='Invalid password'
            )
            db.session.add(login_history)
            db.session.commit()
            return {'error': 'Invalid credentials'}
        
        try:
            # Generate tokens
            access_token = create_access_token(
                identity=user.id,
                expires_delta=timedelta(hours=1)
            )
            refresh_token = create_refresh_token(
                identity=user.id,
                expires_delta=timedelta(days=30)
            )
            
            # Create session
            session = UserSession(
                user_id=user.id,
                access_token=access_token,
                refresh_token=refresh_token,
                ip_address=ip_address,
                user_agent=user_agent,
                expires_at=datetime.utcnow() + timedelta(hours=1)
            )
            db.session.add(session)
            
            # Log successful login
            login_history = LoginHistory(
                user_id=user.id,
                login_time=datetime.utcnow(),
                ip_address=ip_address,
                user_agent=user_agent,
                success=True
            )
            db.session.add(login_history)
            
            # Update user status
            user.online_status = 'online'
            user.last_seen = datetime.utcnow()
            
            db.session.commit()
            
            # Log action
            AuditLog.log_action(
                user_id=user.id,
                action='login',
                resource_type='user',
                resource_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent,
                details={'success': True}
            )
            
            return {
                'success': True,
                'access_token': access_token,
                'refresh_token': refresh_token,
                'user': user.to_dict(include_private=True),
                'session_id': session.id
            }
            
        except Exception as e:
            db.session.rollback()
            return {'error': f'Login failed: {str(e)}'}
    
    @staticmethod
    def logout_user(user_id: int, session_id: int = None) -> bool:
        """
        Log out a user
        
        Args:
            user_id: User ID
            session_id: Session ID (optional)
        
        Returns:
            True if successful, False otherwise
        """
        try:
            if session_id:
                # Logout specific session
                session = UserSession.query.filter_by(
                    id=session_id,
                    user_id=user_id,
                    is_active=True
                ).first()
                if session:
                    session.is_active = False
            
            # Check if user has any active sessions
            active_sessions = UserSession.query.filter_by(
                user_id=user_id,
                is_active=True
            ).count()
            
            if active_sessions == 0:
                # Update user status to offline
                user = User.query.get(user_id)
                if user:
                    user.online_status = 'offline'
                    user.last_seen = datetime.utcnow()
            
            # Log logout
            login_history = LoginHistory.query.filter_by(
                user_id=user_id,
                logout_time=None
            ).order_by(LoginHistory.login_time.desc()).first()
            
            if login_history:
                login_history.logout_time = datetime.utcnow()
            
            # Audit log
            AuditLog.log_action(
                user_id=user_id,
                action='logout',
                resource_type='user',
                resource_id=user_id
            )
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            return False
    
    @staticmethod
    def refresh_token(refresh_token: str) -> dict:
        """
        Refresh access token using refresh token
        
        Args:
            refresh_token: Refresh token
        
        Returns:
            Dictionary with new access token or error
        """
        try:
            # Decode refresh token
            decoded = decode_token(refresh_token)
            user_id = decoded['sub']
            
            # Verify session exists and is active
            session = UserSession.query.filter_by(
                user_id=user_id,
                refresh_token=refresh_token,
                is_active=True
            ).first()
            
            if not session:
                return {'error': 'Invalid or expired refresh token'}
            
            # Generate new access token
            new_access_token = create_access_token(
                identity=user_id,
                expires_delta=timedelta(hours=1)
            )
            
            # Update session
            session.access_token = new_access_token
            session.expires_at = datetime.utcnow() + timedelta(hours=1)
            db.session.commit()
            
            # Audit log
            AuditLog.log_action(
                user_id=user_id,
                action='refresh_token',
                resource_type='session',
                resource_id=session.id
            )
            
            return {
                'success': True,
                'access_token': new_access_token
            }
            
        except Exception as e:
            return {'error': f'Token refresh failed: {str(e)}'}
    
    @staticmethod
    def verify_email(user_id: int) -> bool:
        """
        Verify a user's email address
        
        Args:
            user_id: User ID
        
        Returns:
            True if successful, False otherwise
        """
        try:
            user = User.query.get(user_id)
            if not user:
                return False
            
            user.is_verified = True
            db.session.commit()
            
            AuditLog.log_action(
                user_id=user_id,
                action='verify_email',
                resource_type='user',
                resource_id=user_id,
                details={'verified': True}
            )
            
            return True
            
        except Exception as e:
            db.session.rollback()
            return False
    
    @staticmethod
    def change_password(user_id: int, old_password: str, new_password: str) -> dict:
        """
        Change user's password
        
        Args:
            user_id: User ID
            old_password: Current password
            new_password: New password
        
        Returns:
            Dictionary with success or error
        """
        # Validate new password
        validation = AuthService._validate_password(new_password)
        if validation.get('error'):
            return validation
        
        user = User.query.get(user_id)
        if not user:
            return {'error': 'User not found'}
        
        # Verify old password
        if not AuthService.bcrypt.check_password_hash(user.password_hash, old_password):
            return {'error': 'Current password is incorrect'}
        
        try:
            # Hash new password
            new_password_hash = AuthService.bcrypt.generate_password_hash(new_password).decode('utf-8')
            user.password_hash = new_password_hash
            
            # Re-encrypt private key with new password
            # First decrypt with old password
            private_key = CryptoService.decrypt_private_key_with_password(
                user.encrypted_private_key,
                old_password
            )
            
            # Then re-encrypt with new password
            encrypted_private_key = CryptoService.encrypt_private_key_with_password(
                private_key,
                new_password
            )
            user.encrypted_private_key = encrypted_private_key
            
            db.session.commit()
            
            AuditLog.log_action(
                user_id=user_id,
                action='change_password',
                resource_type='user',
                resource_id=user_id,
                details={'success': True}
            )
            
            return {'success': True}
            
        except Exception as e:
            db.session.rollback()
            return {'error': f'Password change failed: {str(e)}'}
    
    @staticmethod
    def auto_verify_all_users() -> dict:
        """
        Auto-verify all users (for development)
        
        Returns:
            Dictionary with count of verified users
        """
        try:
            users = User.query.filter_by(is_verified=False).all()
            count = len(users)
            
            for user in users:
                user.is_verified = True
            
            db.session.commit()
            
            return {
                'success': True,
                'message': f'Auto-verified {count} users',
                'count': count
            }
            
        except Exception as e:
            db.session.rollback()
            return {'error': f'Failed to auto-verify users: {str(e)}'}
    
    @staticmethod
    def _validate_registration(username: str, email: str, password: str) -> dict:
        """Validate registration input"""
        # Validate username
        if not username or len(username) < 3:
            return {'error': 'Username must be at least 3 characters long'}
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return {'error': 'Username can only contain letters, numbers, and underscores'}
        
        # Validate email
        if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
            return {'error': 'Invalid email address'}
        
        # Validate password
        password_validation = AuthService._validate_password(password)
        if password_validation.get('error'):
            return password_validation
        
        return {'success': True}
    
    @staticmethod
    def _validate_password(password: str) -> dict:
        """Validate password strength"""
        if len(password) < 8:
            return {'error': 'Password must be at least 8 characters long'}
        if not re.search(r'[A-Z]', password):
            return {'error': 'Password must contain at least one uppercase letter'}
        if not re.search(r'[a-z]', password):
            return {'error': 'Password must contain at least one lowercase letter'}
        if not re.search(r'\d', password):
            return {'error': 'Password must contain at least one number'}
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return {'error': 'Password must contain at least one special character'}
        return {'success': True}