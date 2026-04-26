from flask import Blueprint, request, jsonify, current_app
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import EmotionRecognitionService

recognition_bp = Blueprint('recognition', __name__)

emotion_service = None

def get_emotion_service():
    global emotion_service
    if emotion_service is None:
        emotion_service = EmotionRecognitionService(config=current_app.config)
    return emotion_service

@recognition_bp.route('/video', methods=['POST'])
def recognize_video():
    data = request.get_json()
    
    video_path = data.get('video_path')
    file_id = data.get('file_id')
    
    if not video_path and not file_id:
        return jsonify({'success': False, 'message': '缺少视频路径或文件ID'}), 400
    
    if not video_path and file_id:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        for filename in os.listdir(upload_folder):
            if file_id in filename:
                video_path = os.path.join(upload_folder, filename)
                break
    
    if not video_path or not os.path.exists(video_path):
        return jsonify({'success': False, 'message': '视频文件不存在'}), 404
    
    try:
        service = get_emotion_service()
        result = service.recognize_emotion(
            video_path=video_path,
            detect_fake_smile=True,
            detect_suppressed=True
        )
        
        return jsonify(result)
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'message': f'识别过程中出现错误: {str(e)}',
            'error_details': traceback.format_exc()
        }), 500

@recognition_bp.route('/audio', methods=['POST'])
def recognize_audio():
    data = request.get_json()
    
    audio_path = data.get('audio_path')
    file_id = data.get('file_id')
    
    if not audio_path and not file_id:
        return jsonify({'success': False, 'message': '缺少音频路径或文件ID'}), 400
    
    if not audio_path and file_id:
        upload_folder = current_app.config['UPLOAD_FOLDER']
        for filename in os.listdir(upload_folder):
            if file_id in filename:
                audio_path = os.path.join(upload_folder, filename)
                break
    
    if not audio_path or not os.path.exists(audio_path):
        return jsonify({'success': False, 'message': '音频文件不存在'}), 404
    
    try:
        service = get_emotion_service()
        result = service.recognize_emotion(
            audio_path=audio_path,
            detect_fake_smile=False,
            detect_suppressed=False
        )
        
        return jsonify(result)
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'message': f'识别过程中出现错误: {str(e)}',
            'error_details': traceback.format_exc()
        }), 500

@recognition_bp.route('/multimodal', methods=['POST'])
def recognize_multimodal():
    data = request.get_json()
    
    video_path = data.get('video_path')
    audio_path = data.get('audio_path')
    video_file_id = data.get('video_file_id')
    audio_file_id = data.get('audio_file_id')
    extract_audio_from_video = data.get('extract_audio_from_video', True)
    
    upload_folder = current_app.config['UPLOAD_FOLDER']
    
    if not video_path and video_file_id:
        for filename in os.listdir(upload_folder):
            if video_file_id in filename:
                video_path = os.path.join(upload_folder, filename)
                break
    
    if not audio_path and audio_file_id:
        for filename in os.listdir(upload_folder):
            if audio_file_id in filename:
                audio_path = os.path.join(upload_folder, filename)
                break
    
    if not video_path and not audio_path:
        return jsonify({'success': False, 'message': '至少需要提供视频或音频路径'}), 400
    
    if video_path and not os.path.exists(video_path):
        return jsonify({'success': False, 'message': '视频文件不存在'}), 404
    
    if audio_path and not os.path.exists(audio_path):
        return jsonify({'success': False, 'message': '音频文件不存在'}), 404
    
    try:
        service = get_emotion_service()
        
        if video_path and extract_audio_from_video and not audio_path:
            result = service.recognize_from_combined(
                video_path=video_path,
                extract_audio_from_video=True
            )
        else:
            result = service.recognize_emotion(
                video_path=video_path,
                audio_path=audio_path,
                detect_fake_smile=True,
                detect_suppressed=True
            )
        
        return jsonify(result)
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'message': f'识别过程中出现错误: {str(e)}',
            'error_details': traceback.format_exc()
        }), 500

@recognition_bp.route('/upload-and-recognize', methods=['POST'])
def upload_and_recognize():
    video_file = request.files.get('video')
    audio_file = request.files.get('audio')
    extract_audio = request.form.get('extract_audio', 'true').lower() == 'true'
    
    if not video_file and not audio_file:
        return jsonify({'success': False, 'message': '至少需要上传视频或音频文件'}), 400
    
    upload_folder = current_app.config['UPLOAD_FOLDER']
    video_path = None
    audio_path = None
    
    try:
        if video_file:
            video_filename = f"{video_file.filename}"
            video_path = os.path.join(upload_folder, video_filename)
            video_file.save(video_path)
        
        if audio_file:
            audio_filename = f"{audio_file.filename}"
            audio_path = os.path.join(upload_folder, audio_filename)
            audio_file.save(audio_path)
        
        service = get_emotion_service()
        
        if video_path and extract_audio and not audio_path:
            result = service.recognize_from_combined(
                video_path=video_path,
                extract_audio_from_video=True
            )
        else:
            result = service.recognize_emotion(
                video_path=video_path,
                audio_path=audio_path,
                detect_fake_smile=bool(video_path),
                detect_suppressed=bool(video_path and audio_path)
            )
        
        return jsonify(result)
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'message': f'处理过程中出现错误: {str(e)}',
            'error_details': traceback.format_exc()
        }), 500

@recognition_bp.route('/health', methods=['GET'])
def recognition_health():
    return jsonify({
        'success': True,
        'message': '识别服务运行正常',
        'models_loaded': emotion_service is not None
    })
