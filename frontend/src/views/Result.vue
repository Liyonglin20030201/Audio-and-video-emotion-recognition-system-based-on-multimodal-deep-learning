<template>
  <div class="result page-container">
    <h2 class="page-title">
      <i class="el-icon-data-analysis"></i>
      情感识别结果
    </h2>
    
    <div v-if="!resultData" class="empty-state">
      <el-empty description="暂无识别结果">
        <el-button type="primary" @click="goToUpload">
          开始识别
        </el-button>
      </el-empty>
    </div>
    
    <div v-else>
      <div class="result-summary card-wrapper">
        <div class="summary-content">
          <div class="main-emotion">
            <div class="emotion-icon">
              <i :class="getEmotionIcon(resultData.emotion?.predicted_label)"></i>
            </div>
            <div class="emotion-info">
              <h3>识别结果</h3>
              <el-tag 
                :type="getEmotionTagType(resultData.emotion?.predicted_label)"
                size="large"
              >
                {{ resultData.emotion?.predicted_label }}
              </el-tag>
              <p class="confidence">
                置信度: <strong>{{ (resultData.emotion?.predicted_probability * 100).toFixed(1) }}%</strong>
              </p>
            </div>
          </div>
          
          <div class="result-info">
            <el-descriptions :column="2" border>
              <el-descriptions-item label="记录ID">
                <el-tag type="info">{{ resultData.id }}</el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="识别时间">
                {{ formatDate(resultData.timestamp) }}
              </el-descriptions-item>
              <el-descriptions-item label="输入类型">
                <el-tag :type="getInputTypeTagType(resultData.inputType)">
                  {{ getInputTypeLabel(resultData.inputType) }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="状态">
                <el-tag :type="resultData.success ? 'success' : 'danger'">
                  {{ resultData.success ? '识别成功' : '识别失败' }}
                </el-tag>
              </el-descriptions-item>
            </el-descriptions>
          </div>
        </div>
      </div>
      
      <el-row :gutter="20">
        <el-col :span="12">
          <div class="card-wrapper">
            <h3 class="card-title">
              <i class="el-icon-pie-chart"></i>
              情感概率分布
            </h3>
            <div ref="pieChart" class="chart-container"></div>
          </div>
        </el-col>
        
        <el-col :span="12">
          <div class="card-wrapper">
            <h3 class="card-title">
              <i class="el-icon-data-board"></i>
              情感概率对比
            </h3>
            <div ref="barChart" class="chart-container"></div>
          </div>
        </el-col>
      </el-row>
      
      <div v-if="resultData.special_detections" class="card-wrapper mt-20">
        <h3 class="card-title">
          <i class="el-icon-search"></i>
          特殊检测结果
        </h3>
        
        <el-row :gutter="20">
          <el-col :span="12">
            <div class="detection-card">
              <div class="detection-header">
                <i class="el-icon-question"></i>
                <h4>假笑检测</h4>
              </div>
              
              <div class="detection-content">
                <div class="detection-status">
                  <el-tag 
                    :type="resultData.special_detections.fake_smile?.is_fake_smile ? 'warning' : 'success'"
                    size="large"
                  >
                    {{ resultData.special_detections.fake_smile?.is_fake_smile ? '检测到假笑' : '真实表情' }}
                  </el-tag>
                </div>
                
                <div class="detection-metrics">
                  <div class="metric-item">
                    <span class="metric-label">假笑置信度</span>
                    <el-progress 
                      :percentage="(resultData.special_detections.fake_smile?.fake_smile_confidence * 100).toFixed(0)"
                      :color="'#e6a23c'"
                      :stroke-width="20"
                    />
                  </div>
                  <div class="metric-item">
                    <span class="metric-label">真实表情置信度</span>
                    <el-progress 
                      :percentage="(resultData.special_detections.fake_smile?.genuine_smile_confidence * 100).toFixed(0)"
                      :color="'#67c23a'"
                      :stroke-width="20"
                    />
                  </div>
                </div>
                
                <div class="detection-description">
                  <p v-if="resultData.special_detections.fake_smile?.is_fake_smile">
                    <i class="el-icon-warning"></i>
                    检测到假笑特征。分析表明，表情可能并非完全出自内心，建议结合语境进一步判断。
                  </p>
                  <p v-else>
                    <i class="el-icon-circle-check"></i>
                    表情特征符合真实情感表达，未检测到假笑迹象。
                  </p>
                </div>
              </div>
            </div>
          </el-col>
          
          <el-col :span="12">
            <div class="detection-card">
              <div class="detection-header">
                <i class="el-icon-lock"></i>
                <h4>压抑情绪检测</h4>
              </div>
              
              <div class="detection-content">
                <div class="detection-status">
                  <el-tag 
                    :type="resultData.special_detections.suppressed_emotion?.is_suppressed ? 'danger' : 'success'"
                    size="large"
                  >
                    {{ resultData.special_detections.suppressed_emotion?.is_suppressed ? '检测到压抑情绪' : '情绪表达自然' }}
                  </el-tag>
                </div>
                
                <div class="detection-metrics">
                  <div class="metric-item">
                    <span class="metric-label">压抑情绪置信度</span>
                    <el-progress 
                      :percentage="(resultData.special_detections.suppressed_emotion?.suppression_confidence * 100).toFixed(0)"
                      :color="'#f56c6c'"
                      :stroke-width="20"
                    />
                  </div>
                  <div class="metric-item" v-if="resultData.special_detections.suppressed_emotion?.is_suppressed">
                    <span class="metric-label">被压抑的情感</span>
                    <el-tag type="danger">
                      {{ getEmotionLabel(resultData.special_detections.suppressed_emotion?.suppressed_emotion) }}
                    </el-tag>
                    <span class="suppressed-confidence">
                      ({{ (resultData.special_detections.suppressed_emotion?.suppressed_emotion_confidence * 100).toFixed(1) }}%)
                    </span>
                  </div>
                </div>
                
                <div v-if="resultData.special_detections.suppressed_emotion?.all_emotion_probabilities" class="radar-chart-container">
                  <div ref="radarChart" class="radar-chart"></div>
                </div>
                
                <div class="detection-description">
                  <p v-if="resultData.special_detections.suppressed_emotion?.is_suppressed">
                    <i class="el-icon-warning"></i>
                    检测到情绪压抑迹象。分析表明存在语音紧张、微表情异常等特征，建议关注情绪状态。
                  </p>
                  <p v-else>
                    <i class="el-icon-circle-check"></i>
                    情绪表达自然流畅，未检测到明显的压抑特征。
                  </p>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
      
      <div class="card-wrapper mt-20">
        <h3 class="card-title">
          <i class="el-icon-info"></i>
          技术分析详情
        </h3>
        
        <el-row :gutter="20">
          <el-col :span="12" v-if="resultData.visual_analysis">
            <div class="analysis-section">
              <h4>
                <i class="el-icon-video-camera"></i>
                视觉特征分析
              </h4>
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item 
                  v-if="resultData.visual_analysis.video_info"
                  label="视频信息"
                >
                  <p>分辨率: {{ resultData.visual_analysis.video_info.width }} x {{ resultData.visual_analysis.video_info.height }}</p>
                  <p>帧率: {{ resultData.visual_analysis.video_info.fps }} FPS</p>
                  <p>时长: {{ resultData.visual_analysis.video_info.duration?.toFixed(2) }} 秒</p>
                </el-descriptions-item>
                <el-descriptions-item label="CNN特征">
                  空间特征维度: {{ resultData.visual_analysis.cnn_features_shape?.join(' x ') }}
                </el-descriptions-item>
                <el-descriptions-item label="3DCNN特征">
                  时空特征维度: {{ resultData.visual_analysis.c3d_features_shape?.join(' x ') }}
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </el-col>
          
          <el-col :span="12" v-if="resultData.audio_analysis">
            <div class="analysis-section">
              <h4>
                <i class="el-icon-microphone"></i>
                音频特征分析
              </h4>
              <el-descriptions :column="1" border size="small">
                <el-descriptions-item 
                  v-if="resultData.audio_analysis.audio_info"
                  label="音频信息"
                >
                  <p>采样率: {{ resultData.audio_analysis.audio_info.sample_rate }} Hz</p>
                  <p>时长: {{ resultData.audio_analysis.audio_info.duration?.toFixed(2) }} 秒</p>
                  <p>RMS能量: {{ resultData.audio_analysis.audio_info.rms?.toFixed(4) }}</p>
                </el-descriptions-item>
                <el-descriptions-item label="LSTM特征">
                  时序特征维度: {{ resultData.audio_analysis.lstm_features_shape?.join(' x ') }}
                </el-descriptions-item>
                <el-descriptions-item label="Transformer特征">
                  注意力特征维度: {{ resultData.audio_analysis.transformer_features_shape?.join(' x ') }}
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </el-col>
        </el-row>
        
        <div v-if="resultData.fusion_info" class="fusion-info mt-20">
          <h4>
            <i class="el-icon-share"></i>
            多模态融合
          </h4>
          <el-alert
            title="特征融合完成"
            type="success"
            :closable="false"
            show-icon
          >
            <span slot="default">
              融合特征维度: {{ resultData.fusion_info.fusion_features_shape?.join(' x ') }}
            </span>
          </el-alert>
        </div>
      </div>
      
      <div class="action-buttons mt-20">
        <el-button type="primary" @click="exportResult">
          <i class="el-icon-download"></i>
          导出报告
        </el-button>
        <el-button @click="goToUpload">
          <i class="el-icon-upload"></i>
          继续识别
        </el-button>
        <el-button @click="goToHistory">
          <i class="el-icon-document"></i>
          查看历史
        </el-button>
      </div>
    </div>
  </div>
</template>

<script>
import * as echarts from 'echarts'

export default {
  name: 'Result',
  data() {
    return {
      pieChart: null,
      barChart: null,
      radarChart: null
    }
  },
  computed: {
    resultData() {
      return this.$store.getters.getCurrentResult || this.$store.getters.getHistoryRecords[0]
    }
  },
  watch: {
    resultData: {
      handler() {
        this.$nextTick(() => {
          this.initCharts()
        })
      },
      immediate: true,
      deep: true
    }
  },
  methods: {
    formatDate(timestamp) {
      if (!timestamp) return '-'
      const date = new Date(timestamp)
      return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
      })
    },
    
    getInputTypeLabel(type) {
      const labels = {
        'video': '视频',
        'audio': '音频',
        'multimodal': '多模态'
      }
      return labels[type] || type
    },
    
    getInputTypeTagType(type) {
      const types = {
        'video': 'primary',
        'audio': 'success',
        'multimodal': 'warning'
      }
      return types[type] || 'info'
    },
    
    getEmotionTagType(emotion) {
      const types = {
        '中性': 'info',
        '开心': 'success',
        '悲伤': 'danger',
        '愤怒': 'danger',
        '恐惧': 'warning',
        '惊讶': 'primary',
        '厌恶': 'danger',
        '假笑': 'warning',
        '压抑': 'danger'
      }
      return types[emotion] || 'info'
    },
    
    getEmotionIcon(emotion) {
      const icons = {
        '中性': 'el-icon-user',
        '开心': 'el-icon-smile',
        '悲伤': 'el-icon-sad',
        '愤怒': 'el-icon-zoom-out',
        '恐惧': 'el-icon-warning',
        '惊讶': 'el-icon-bell',
        '厌恶': 'el-icon-cry',
        '假笑': 'el-icon-question',
        '压抑': 'el-icon-lock'
      }
      return icons[emotion] || 'el-icon-user'
    },
    
    getEmotionLabel(index) {
      const labels = ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑']
      return labels[index] || '未知'
    },
    
    initCharts() {
      if (!this.resultData || !this.resultData.emotion) return
      
      this.initPieChart()
      this.initBarChart()
      this.initRadarChart()
    },
    
    initPieChart() {
      const pieChartDom = this.$refs.pieChart
      if (!pieChartDom) return
      
      if (this.pieChart) {
        this.pieChart.dispose()
      }
      
      this.pieChart = echarts.init(pieChartDom)
      
      const probabilities = this.resultData.emotion.all_probabilities || {}
      const pieData = Object.entries(probabilities).map(([name, value]) => ({
        name,
        value: (value * 100).toFixed(1)
      })).filter(item => parseFloat(item.value) > 0.1)
      
      const colors = [
        '#909399', '#67c23a', '#f56c6c', '#e6a23c', 
        '#909399', '#409eff', '#f56c6c', '#e6a23c', '#f56c6c'
      ]
      
      const option = {
        tooltip: {
          trigger: 'item',
          formatter: '{a} <br/>{b}: {c}% ({d}%)'
        },
        legend: {
          orient: 'vertical',
          left: 'left',
          top: 'center'
        },
        series: [
          {
            name: '情感概率',
            type: 'pie',
            radius: ['40%', '70%'],
            avoidLabelOverlap: false,
            itemStyle: {
              borderRadius: 10,
              borderColor: '#fff',
              borderWidth: 2
            },
            label: {
              show: true,
              formatter: '{b}: {c}%'
            },
            emphasis: {
              label: {
                show: true,
                fontSize: 16,
                fontWeight: 'bold'
              }
            },
            labelLine: {
              show: true
            },
            data: pieData,
            color: colors
          }
        ]
      }
      
      this.pieChart.setOption(option)
    },
    
    initBarChart() {
      const barChartDom = this.$refs.barChart
      if (!barChartDom) return
      
      if (this.barChart) {
        this.barChart.dispose()
      }
      
      this.barChart = echarts.init(barChartDom)
      
      const probabilities = this.resultData.emotion.all_probabilities || {}
      const categories = Object.keys(probabilities)
      const values = Object.values(probabilities).map(v => (v * 100).toFixed(1))
      
      const colors = categories.map(cat => {
        const colorMap = {
          '中性': '#909399',
          '开心': '#67c23a',
          '悲伤': '#f56c6c',
          '愤怒': '#f56c6c',
          '恐惧': '#e6a23c',
          '惊讶': '#409eff',
          '厌恶': '#f56c6c',
          '假笑': '#e6a23c',
          '压抑': '#f56c6c'
        }
        return colorMap[cat] || '#909399'
      })
      
      const option = {
        tooltip: {
          trigger: 'axis',
          axisPointer: {
            type: 'shadow'
          },
          formatter: '{b}: {c}%'
        },
        grid: {
          left: '3%',
          right: '4%',
          bottom: '3%',
          containLabel: true
        },
        xAxis: {
          type: 'category',
          data: categories,
          axisLabel: {
            rotate: 45
          }
        },
        yAxis: {
          type: 'value',
          name: '概率 (%)',
          max: 100
        },
        series: [
          {
            name: '情感概率',
            type: 'bar',
            barWidth: '60%',
            data: values.map((value, index) => ({
              value: parseFloat(value),
              itemStyle: {
                color: colors[index]
              }
            })),
            label: {
              show: true,
              position: 'top',
              formatter: '{c}%'
            }
          }
        ]
      }
      
      this.barChart.setOption(option)
    },
    
    initRadarChart() {
      const radarChartDom = this.$refs.radarChart
      if (!radarChartDom || !this.resultData.special_detections?.suppressed_emotion) return
      
      if (this.radarChart) {
        this.radarChart.dispose()
      }
      
      this.radarChart = echarts.init(radarChartDom)
      
      const probabilities = this.resultData.special_detections.suppressed_emotion.all_emotion_probabilities
      const labels = ['中性', '开心', '悲伤', '愤怒', '恐惧', '惊讶', '厌恶', '假笑', '压抑']
      
      const radarData = labels.map((label, index) => ({
        name: label,
        max: 1
      }))
      
      const values = probabilities ? probabilities.map(p => parseFloat(p).toFixed(3)) : Array(9).fill(0)
      
      const option = {
        title: {
          text: '压抑情绪概率分布',
          left: 'center',
          textStyle: {
            fontSize: 14
          }
        },
        tooltip: {
          trigger: 'item'
        },
        radar: {
          indicator: radarData,
          center: ['50%', '55%'],
          radius: '65%'
        },
        series: [
          {
            name: '情绪概率',
            type: 'radar',
            data: [
              {
                value: values,
                name: '概率分布',
                areaStyle: {
                  color: 'rgba(102, 126, 234, 0.3)'
                },
                lineStyle: {
                  color: '#667eea'
                },
                itemStyle: {
                  color: '#667eea'
                }
              }
            ]
          }
        ]
      }
      
      this.radarChart.setOption(option)
    },
    
    exportResult() {
      this.$message.info('报告导出功能开发中...')
    },
    
    goToUpload() {
      this.$router.push('/upload')
    },
    
    goToHistory() {
      this.$router.push('/history')
    }
  },
  beforeDestroy() {
    if (this.pieChart) {
      this.pieChart.dispose()
    }
    if (this.barChart) {
      this.barChart.dispose()
    }
    if (this.radarChart) {
      this.radarChart.dispose()
    }
  },
  mounted() {
    this.$nextTick(() => {
      this.initCharts()
    })
  }
}
</script>

<style lang="scss" scoped>
.result {
  .empty-state {
    padding: 60px 0;
  }
  
  .result-summary {
    .summary-content {
      display: flex;
      flex-wrap: wrap;
      
      .main-emotion {
        display: flex;
        align-items: center;
        margin-right: 40px;
        margin-bottom: 20px;
        
        .emotion-icon {
          width: 80px;
          height: 80px;
          border-radius: 50%;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          display: flex;
          align-items: center;
          justify-content: center;
          margin-right: 20px;
          
          i {
            font-size: 40px;
            color: #fff;
          }
        }
        
        .emotion-info {
          h3 {
            margin: 0 0 10px 0;
            font-size: 16px;
            color: #606266;
          }
          
          .confidence {
            margin-top: 10px;
            font-size: 14px;
            color: #909399;
            
            strong {
              color: #667eea;
              font-size: 18px;
            }
          }
        }
      }
      
      .result-info {
        flex: 1;
        min-width: 300px;
      }
    }
  }
  
  .chart-container {
    height: 350px;
    width: 100%;
  }
  
  .radar-chart-container {
    .radar-chart {
      height: 200px;
      width: 100%;
    }
  }
  
  .detection-card {
    background: #f5f7fa;
    border-radius: 8px;
    padding: 20px;
    
    .detection-header {
      display: flex;
      align-items: center;
      margin-bottom: 15px;
      
      i {
        font-size: 24px;
        color: #667eea;
        margin-right: 10px;
      }
      
      h4 {
        margin: 0;
        font-size: 16px;
        font-weight: bold;
        color: #303133;
      }
    }
    
    .detection-content {
      .detection-status {
        text-align: center;
        margin-bottom: 15px;
      }
      
      .detection-metrics {
        margin-bottom: 15px;
        
        .metric-item {
          margin-bottom: 10px;
          
          .metric-label {
            display: block;
            margin-bottom: 5px;
            font-size: 12px;
            color: #606266;
          }
          
          .suppressed-confidence {
            margin-left: 10px;
            font-size: 12px;
            color: #909399;
          }
        }
      }
      
      .detection-description {
        background: #fff;
        padding: 15px;
        border-radius: 6px;
        border-left: 4px solid #667eea;
        
        p {
          margin: 0;
          font-size: 13px;
          color: #606266;
          line-height: 1.6;
          
          i {
            margin-right: 5px;
            color: #e6a23c;
          }
        }
      }
    }
  }
  
  .analysis-section {
    h4 {
      display: flex;
      align-items: center;
      font-size: 14px;
      font-weight: bold;
      color: #303133;
      margin-bottom: 10px;
      
      i {
        margin-right: 8px;
        color: #667eea;
      }
    }
  }
  
  .fusion-info {
    h4 {
      display: flex;
      align-items: center;
      font-size: 14px;
      font-weight: bold;
      color: #303133;
      margin-bottom: 10px;
      
      i {
        margin-right: 8px;
        color: #67c23a;
      }
    }
  }
  
  .action-buttons {
    text-align: center;
    
    .el-button {
      margin: 0 10px;
    }
  }
}
</style>
