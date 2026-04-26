from flask import Blueprint, request, jsonify, current_app
import os
import uuid
import base64
import wave
import tempfile

recording_bp = Blueprint('recording', __name__)

@recording_bp.route('/start', methods=['POST'])
def start_recording():
    data = request.get_json()
    
    recording_id = str(uuid.uuid4())
    recording_type = data.get('type', 'video')
    
    current_app.recording_sessions = getattr(current_app, 'recording_sessions', {})
    current_app.recording_sessions[recording_id] = {
        'type': recording_type,
        'chunks': [],
        'start_time': os.times()
    }
    
    return jsonify({
        'success': True,
        'message': '录制开始',
        'data': {
            'recording_id': recording_id,
            'type': recording_type
        }
    })

@recording_bp.route('/chunk', methods=['POST'])
def upload_chunk():
    data = request.get_json()
    
    recording_id = data.get('recording_id')
    chunk_data = data.get('chunk')
    chunk_index = data.get('index', 0)
    
    if not recording_id or not chunk_data:
        return jsonify({'success': False, 'message': '缺少必要参数'}), 400
    
    current_app.recording_sessions = getattr(current_app, 'recording_sessions', {})
    
    if recording_id not in current_app.recording_sessions:
        return jsonify({'success': False, 'message': '录制会话不存在'}), 404
    
    if chunk_data.startswith('data:'):
        chunk_data = chunk_data.split(',', 1)[1]
    
    try:
        binary_data = base64.b64decode(chunk_data)
        current_app.recording_sessions[recording_id]['chunks'].append({
            'index': chunk_index,
            'data': binary_data
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'解码chunk失败: {str(e)}'}), 400
    
    return jsonify({
        'success': True,
        'message': f'Chunk {chunk_index} 接收成功',
        'data': {
            'recording_id': recording_id,
            'chunk_index': chunk_index,
            'chunks_received': len(current_app.recording_sessions[recording_id]['chunks'])
        }
    })

@recording_bp.route('/stop', methods=['POST'])
def stop_recording():
    data = request.get_json()
    
    recording_id = data.get('recording_id')
    
    if not recording_id:
        return jsonify({'success': False, 'message': '缺少recording_id'}), 400
    
    current_app.recording_sessions = getattr(current_app, 'recording_sessions', {})
    
    if recording_id not in current_app.recording_sessions:
        return jsonify({'success': False, 'message': '录制会话不存在'}), 404
    
    session = current_app.recording_sessions[recording_id]
    
    session['chunks'].sort(key=lambda x: x['index'])
    all_data = b''.join([chunk['data'] for chunk in session['chunks']])
    
    file_ext = 'webm' if session['type'] == 'video' else 'wav'
    save_filename = f"{recording_id}_recording.{file_ext}"
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], save_filename)
    
    try:
        if session['type'] == 'audio' and file_ext == 'wav':
            with wave.open(save_path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(44100)
                wf.writeframes(all_data)
        else:
            with open(save_path, 'wb') as f:
                f.write(all_data)
    except Exception as e:
        return jsonify({'success': False, 'message': f'保存文件失败: {str(e)}'}), 500
    
    del current_app.recording_sessions[recording_id]
    
    return jsonify({
        'success': True,
        'message': '录制完成，文件已保存',
        'data': {
            'recording_id': recording_id,
            'file_path': save_path,
            'file_size': os.path.getsize(save_path),
            'type': session['type']
        }
    })

@recording_bp.route('/audio-blob', methods=['POST'])
def upload_audio_blob():
    if 'audio' not in request.files:
        return jsonify({'success': False, 'message': '没有找到音频文件'}), 400
    
    audio_file = request.files['audio']
    
    recording_id = str(uuid.uuid4())
    save_filename = f"{recording_id}_audio.webm"
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], save_filename)
    
    audio_file.save(save_path)
    
    return jsonify({
        'success': True,
        'message': '音频录制文件上传成功',
        'data': {
            'file_id': recording_id,
            'file_path': save_path,
            'file_size': os.path.getsize(save_path)
        }
    })

@recording_bp.route('/video-blob', methods=['POST'])
def upload_video_blob():
    if 'video' not in request.files:
        return jsonify({'success': False, 'message': '没有找到视频文件'}), 400
    
    video_file = request.files['video']
    
    recording_id = str(uuid.uuid4())
    save_filename = f"{recording_id}_video.webm"
    save_path = os.path.join(current_app.config['UPLOAD_FOLDER'], save_filename)
    
    video_file.save(save_path)
    
    return jsonify({
        'success': True,
        'message': '视频录制文件上传成功',
        'data': {
            'file_id': recording_id,
            'file_path': save_path,
            'file_size': os.path.getsize(save_path)
        }
    })
