<template>
  <div class="home page-container">
    <h2 class="page-title">
      <i class="el-icon-home"></i>
      多模态音视频情感识别系统
    </h2>
    
    <div class="intro-section">
      <el-row :gutter="20">
        <el-col :span="12">
          <div class="card-wrapper">
            <h3 class="card-title">
              <i class="el-icon-info"></i>
              系统介绍
            </h3>
            <div class="system-intro">
              <p>
                本系统是一个基于多模态深度学习的音视频情感识别系统，
                通过融合视觉和音频特征，实现精准的情感识别。
              </p>
              <ul>
                <li><strong>视频特征提取：</strong>使用 CNN 和 3DCNN 提取人脸表情的空间特征与时序动态变化</li>
                <li><strong>音频特征提取：</strong>使用 LSTM 和 Transformer 捕捉语音语调的情感韵律</li>
                <li><strong>特征融合：</strong>通过注意力机制和特征拼接构建融合层</li>
                <li><strong>特殊检测：</strong>支持假笑检测和压抑情绪识别</li>
              </ul>
            </div>
          </div>
        </el-col>
        
        <el-col :span="12">
          <div class="card-wrapper">
            <h3 class="card-title">
              <i class="el-icon-setting"></i>
              技术架构
            </h3>
            <div class="tech-architecture">
              <el-timeline>
                <el-timeline-item timestamp="视频处理" placement="top">
                  <el-card>
                    <h4>CNN + 3DCNN</h4>
                    <p>提取人脸表情空间特征和时序动态变化</p>
                  </el-card>
                </el-timeline-item>
                <el-timeline-item timestamp="音频处理" placement="top">
                  <el-card>
                    <h4>LSTM + Transformer</h4>
                    <p>捕捉语音语调情感韵律及环境音关键信息</p>
                  </el-card>
                </el-timeline-item>
                <el-timeline-item timestamp="特征融合" placement="top" type="primary">
                  <el-card>
                    <h4>注意力机制 + 特征拼接</h4>
                    <p>深度融合视觉与音频特征</p>
                  </el-card>
                </el-timeline-item>
                <el-timeline-item timestamp="情感识别" placement="top" type="success">
                  <el-card>
                    <h4>多分类输出</h4>
                    <p>支持9种情感类型，包括假笑和压抑情绪</p>
                  </el-card>
                </el-timeline-item>
              </el-timeline>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>
    
    <div class="quick-actions">
      <el-row :gutter="20">
        <el-col :span="8">
          <div class="action-card" @click="goToUpload">
            <i class="el-icon-upload"></i>
            <h4>文件上传</h4>
            <p>上传音视频文件进行情感识别</p>
            <el-button type="primary" class="action-btn">开始上传</el-button>
          </div>
        </el-col>
        
        <el-col :span="8">
          <div class="action-card" @click="goToRecording">
            <i class="el-icon-video-camera"></i>
            <h4>实时录制</h4>
            <p>实时录制音视频并进行情感分析</p>
            <el-button type="success" class="success-btn">开始录制</el-button>
          </div>
        </el-col>
        
        <el-col :span="8">
          <div class="action-card" @click="goToHistory">
            <i class="el-icon-document"></i>
            <h4>历史记录</h4>
            <p>查看历史识别结果和分析报告</p>
            <el-button type="warning" class="warning-btn">查看记录</el-button>
          </div>
        </el-col>
      </el-row>
    </div>
    
    <div class="application-scenarios card-wrapper">
      <h3 class="card-title">
        <i class="el-icon-share"></i>
        应用场景
      </h3>
      <el-row :gutter="20">
        <el-col :span="8">
          <div class="scenario-item">
            <div class="scenario-icon">
              <i class="el-icon-user"></i>
            </div>
            <h4>心理辅导</h4>
            <p>帮助心理咨询师更准确地了解来访者的真实情绪状态，识别压抑的情绪和伪装的表情</p>
          </div>
        </el-col>
        
        <el-col :span="8">
          <div class="scenario-item">
            <div class="scenario-icon">
              <i class="el-icon-s-custom"></i>
            </div>
            <h4>面试评估</h4>
            <p>在招聘面试中，分析候选人的真实反应，识别紧张、自信等情绪，辅助HR做出更准确的评估</p>
          </div>
        </el-col>
        
        <el-col :span="8">
          <div class="scenario-item">
            <div class="scenario-icon">
              <i class="el-icon-service"></i>
            </div>
            <h4>智能客服</h4>
            <p>在线客服场景中，实时分析用户情绪，当检测到负面情绪时，及时转人工或调整服务策略</p>
          </div>
        </el-col>
      </el-row>
    </div>
  </div>
</template>

<script>
export default {
  name: 'Home',
  methods: {
    goToUpload() {
      this.$router.push('/upload')
    },
    goToRecording() {
      this.$router.push('/recording')
    },
    goToHistory() {
      this.$router.push('/history')
    }
  }
}
</script>

<style lang="scss" scoped>
.home {
  .intro-section {
    margin-bottom: 30px;
    
    .system-intro {
      p {
        line-height: 1.8;
        margin-bottom: 15px;
      }
      
      ul {
        li {
          line-height: 2;
          margin-bottom: 8px;
          padding-left: 10px;
          position: relative;
          
          &:before {
            content: '•';
            color: #667eea;
            font-weight: bold;
            position: absolute;
            left: 0;
          }
        }
      }
    }
    
    .tech-architecture {
      ::v-deep .el-timeline-item__timestamp {
        font-weight: bold;
        color: #667eea;
      }
      
      ::v-deep .el-card {
        .box-card {
          padding: 10px;
        }
        
        h4 {
          margin: 0 0 5px 0;
          font-size: 14px;
          font-weight: bold;
          color: #303133;
        }
        
        p {
          margin: 0;
          font-size: 12px;
          color: #909399;
        }
      }
    }
  }
  
  .quick-actions {
    margin-bottom: 30px;
    
    .action-card {
      background: #fff;
      border-radius: 12px;
      padding: 30px 20px;
      text-align: center;
      cursor: pointer;
      transition: all 0.3s ease;
      box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
      
      &:hover {
        transform: translateY(-5px);
        box-shadow: 0 8px 24px rgba(102, 126, 234, 0.3);
      }
      
      i {
        font-size: 48px;
        color: #667eea;
        margin-bottom: 15px;
      }
      
      h4 {
        font-size: 18px;
        font-weight: bold;
        margin: 0 0 10px 0;
        color: #303133;
      }
      
      p {
        font-size: 14px;
        color: #909399;
        margin: 0 0 15px 0;
        line-height: 1.6;
      }
    }
  }
  
  .application-scenarios {
    .scenario-item {
      text-align: center;
      padding: 20px;
      
      .scenario-icon {
        width: 60px;
        height: 60px;
        border-radius: 50%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        margin: 0 auto 15px;
        
        i {
          font-size: 30px;
          color: #fff;
        }
      }
      
      h4 {
        font-size: 18px;
        font-weight: bold;
        margin: 0 0 10px 0;
        color: #303133;
      }
      
      p {
        font-size: 14px;
        color: #606266;
        line-height: 1.8;
        margin: 0;
      }
    }
  }
}
</style>
