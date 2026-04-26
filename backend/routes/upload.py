from flask import Blueprint, request, jsonify, current_app
import os
import uuid
from werkzeug.utils import secure_filename

upload_bp = Blueprint('upload', __name__)

def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

@upload_bp.route('/video', methods=['POST'])
def upload_video():
    if 'video' not in request.files:
        return jsonify({'success': False, 'message': '没有找到视频文件'}), 400
    
    file = request.files['video']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择文件'}), 400
    
    if not allowed_file(file.filename, current_app.config['ALLOWED_VIDEO_EXTENSIONS']):
        return jsonify({
            'success': False, 
            'message': f'不支持的视频格式，支持的格式: {current_app.config["ALLOWED_VIDEO_EXTENSIONS"]}'
        }), 400
    
    filename = secure_filename(file.filename)
    unique_id = str(uuid.uuid4())
    save_filename = f"{unique_id}_{filename}"
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], save_filename)
    
    file.save(save_path)
    
    return jsonify({
        'success': True,
        'message': '视频上传成功',
        'data': {
            'file_id': unique_id,
            'filename': filename,
            'save_path': save_path,
            'file_size': os.path.getsize(save_path)
        }
    })

@upload_bp.route('/audio', methods=['POST'])
def upload_audio():
    if 'audio' not in request.files:
        return jsonify({'success': False, 'message': '没有找到音频文件'}), 400
    
    file = request.files['audio']
    
    if file.filename == '':
        return jsonify({'success': False, 'message': '没有选择文件'}), 400
    
    if not allowed_file(file.filename, current_app.config['ALLOWED_AUDIO_EXTENSIONS']):
        return jsonify({
            'success': False, 
            'message': f'不支持的音频格式，支持的格式: {current_app.config["ALLOWED_AUDIO_EXTENSIONS"]}'
        }), 400
    
    filename = secure_filename(file.filename)
    unique_id = str(uuid.uuid4())
    save_filename = f"{unique_id}_{filename}"
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], save_filename)
    
    file.save(save_path)
    
    return jsonify({
        'success': True,
        'message': '音频上传成功',
        'data': {
            'file_id': unique_id,
            'filename': filename,
            'save_path': save_path,
            'file_size': os.path.getsize(save_path)
        }
    })

@upload_bp.route('/multimodal', methods=['POST'])
def upload_multimodal():
    video_file = request.files.get('video')
    audio_file = request.files.get('audio')
    
    if not video_file and not audio_file:
        return jsonify({'success': False, 'message': '至少需要上传视频或音频文件'}), 400
    
    result = {
        'success': True,
        'message': '文件上传成功',
        'data': {}
    }
    
    if video_file:
        if video_file.filename == '':
            return jsonify({'success': False, 'message': '视频文件名为空'}), 400
        
        if not allowed_file(video_file.filename, current_app.config['ALLOWED_VIDEO_EXTENSIONS']):
            return jsonify({
                'success': False, 
                'message': f'不支持的视频格式'
            }), 400
        
        filename = secure_filename(video_file.filename)
        unique_id = str(uuid.uuid4())
        save_filename = f"{unique_id}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], save_filename)
        video_file.save(save_path)
        
        result['data']['video'] = {
            'file_id': unique_id,
            'filename': filename,
            'save_path': save_path,
            'file_size': os.path.getsize(save_path)
        }
    
    if audio_file:
        if audio_file.filename == '':
            return jsonify({'success': False, 'message': '音频文件名为空'}), 400
        
        if not allowed_file(audio_file.filename, current_app.config['ALLOWED_AUDIO_EXTENSIONS']):
            return jsonify({
                'success': False, 
                'message': f'不支持的音频格式'
            }), 400
        
        filename = secure_filename(audio_file.filename)
        unique_id = str(uuid.uuid4())
        save_filename = f"{unique_id}_{filename}"
        save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], save_filename)
        audio_file.save(save_path)
        
        result['data']['audio'] = {
            'file_id': unique_id,
            'filename': filename,
            'save_path': save_path,
            'file_size': os.path.getsize(save_path)
        }
    
    return jsonify(result)
