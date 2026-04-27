from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import Config
from routes.upload import upload_bp
from routes.recording import recording_bp
from routes.recognition import recognition_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    app.register_blueprint(upload_bp, url_prefix='/api/upload')
    app.register_blueprint(recording_bp, url_prefix='/api/recording')
    app.register_blueprint(recognition_bp, url_prefix='/api/recognition')
    
    @app.route('/health', methods=['GET'])
    def health_check():
        return jsonify({'status': 'healthy', 'message': '系统运行正常'})
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
