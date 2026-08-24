# backend/routes/status.py
from flask import Blueprint, request, jsonify, send_file
from flask_jwt_extended import jwt_required, get_jwt_identity
from services.status_service import StatusService
import io
import logging

status_bp = Blueprint('status', __name__)
logger = logging.getLogger(__name__)


@status_bp.route('/', methods=['POST'])
@jwt_required()
def create_status():
    """
    Post a status update (text and/or an image), visible to friends for
    24 hours.
    ---
    tags:
      - Status
    parameters:
      - name: caption
        in: formData
        type: string
      - name: image
        in: formData
        type: file
      - name: password
        in: formData
        required: true
        type: string
        description: Needed to sign the post with the poster's private key
      - name: lifetime_hours
        in: formData
        type: integer
        default: 24
      - name: background_color
        in: formData
        type: string
        description: Hex color for a text-only post's background
    responses:
      200:
        description: Status posted
    """
    try:
        user_id = get_jwt_identity()

        caption = request.form.get('caption', '')
        password = request.form.get('password')
        lifetime_hours = request.form.get('lifetime_hours', 24, type=int)
        background_color = request.form.get('background_color')

        if not password:
            return jsonify({'error': 'Password is required'}), 400

        image_data = None
        image_filename = None
        image_mime_type = None
        if 'image' in request.files and request.files['image'].filename:
            image_file = request.files['image']
            image_data = image_file.read()
            image_filename = image_file.filename
            image_mime_type = image_file.content_type

        result = StatusService.create_status(
            user_id=user_id,
            password=password,
            caption=caption,
            image_data=image_data,
            image_filename=image_filename,
            image_mime_type=image_mime_type,
            lifetime_hours=lifetime_hours,
            background_color=background_color
        )

        if result.get('error'):
            return jsonify({'error': result['error']}), 400

        return jsonify(result), 200

    except Exception as e:
        logger.error(f"Create status error: {str(e)}")
        return jsonify({'error': 'Failed to post status'}), 500


@status_bp.route('/feed', methods=['GET'])
@jwt_required()
def get_feed():
    """
    Active statuses from the current user and their friends, grouped by
    poster.
    ---
    tags:
      - Status
    responses:
      200:
        description: Status feed retrieved
    """
    try:
        user_id = get_jwt_identity()
        result = StatusService.get_feed(user_id)
        if result.get('error'):
            return jsonify({'error': result['error']}), 400
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Get status feed error: {str(e)}")
        return jsonify({'error': 'Failed to get status feed'}), 500


@status_bp.route('/<int:status_id>', methods=['GET'])
@jwt_required()
def view_status(status_id):
    """
    Decrypt a status's caption (and mark it viewed, unless you're the
    poster).
    ---
    tags:
      - Status
    parameters:
      - name: status_id
        in: path
        required: true
        type: integer
      - name: password
        in: query
        required: true
        type: string
    responses:
      200:
        description: Status decrypted
    """
    try:
        user_id = get_jwt_identity()
        password = request.args.get('password')
        if not password:
            return jsonify({'error': 'Password is required'}), 400

        result = StatusService.view_status(status_id, user_id, password)
        if result.get('error'):
            return jsonify({'error': result['error']}), 400
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"View status error: {str(e)}")
        return jsonify({'error': 'Failed to view status'}), 500


@status_bp.route('/<int:status_id>/image', methods=['GET'])
@jwt_required()
def get_status_image(status_id):
    """
    Stream a status's decrypted image.
    ---
    tags:
      - Status
    parameters:
      - name: status_id
        in: path
        required: true
        type: integer
      - name: password
        in: query
        required: true
        type: string
    responses:
      200:
        description: Image streamed
    """
    try:
        user_id = get_jwt_identity()
        password = request.args.get('password')
        if not password:
            return jsonify({'error': 'Password is required'}), 400

        result = StatusService.get_status_image(status_id, user_id, password)
        if result.get('error'):
            return jsonify({'error': result['error']}), 400

        return send_file(
            io.BytesIO(result['image_data']),
            mimetype=result['mime_type'],
            as_attachment=False
        )
    except Exception as e:
        logger.error(f"Get status image error: {str(e)}")
        return jsonify({'error': 'Failed to get status image'}), 500


@status_bp.route('/<int:status_id>/viewers', methods=['GET'])
@jwt_required()
def get_viewers(status_id):
    """
    Who has viewed one of your own statuses.
    ---
    tags:
      - Status
    parameters:
      - name: status_id
        in: path
        required: true
        type: integer
    responses:
      200:
        description: Viewer list retrieved
    """
    try:
        user_id = get_jwt_identity()
        result = StatusService.get_viewers(status_id, user_id)
        if result.get('error'):
            return jsonify({'error': result['error']}), 400
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Get status viewers error: {str(e)}")
        return jsonify({'error': 'Failed to get viewers'}), 500


@status_bp.route('/<int:status_id>', methods=['DELETE'])
@jwt_required()
def delete_status(status_id):
    """
    Delete your own status early.
    ---
    tags:
      - Status
    parameters:
      - name: status_id
        in: path
        required: true
        type: integer
    responses:
      200:
        description: Status deleted
    """
    try:
        user_id = get_jwt_identity()
        result = StatusService.delete_status(status_id, user_id)
        if result.get('error'):
            return jsonify({'error': result['error']}), 400
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Delete status error: {str(e)}")
        return jsonify({'error': 'Failed to delete status'}), 500