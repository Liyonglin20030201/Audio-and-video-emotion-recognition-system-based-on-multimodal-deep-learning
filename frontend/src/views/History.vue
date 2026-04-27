<template>
  <div class="history page-container">
    <h2 class="page-title">
      <i class="el-icon-document"></i>
      历史识别记录
    </h2>
    
    <div class="action-bar">
      <el-button 
        type="danger" 
        @click="clearHistory"
        :disabled="historyRecords.length === 0"
      >
        <i class="el-icon-delete"></i>
        清空历史
      </el-button>
      
      <el-input 
        v-model="searchKeyword"
        placeholder="搜索..."
        prefix-icon="el-icon-search"
        style="width: 300px; margin-left: 20px;"
      />
    </div>
    
    <div v-if="historyRecords.length === 0" class="empty-state">
      <el-empty description="暂无历史识别记录">
        <el-button type="primary" @click="goToUpload">
          开始识别
        </el-button>
      </el-empty>
    </div>
    
    <div v-else class="history-list">
      <el-table 
        :data="filteredRecords" 
        style="width: 100%;"
        v-loading="isLoading"
      >
        <el-table-column prop="id" label="记录ID" width="200">
          <template slot-scope="scope">
            <el-tag type="info">{{ scope.row.id }}</el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="timestamp" label="识别时间" width="180">
          <template slot-scope="scope">
            {{ formatDate(scope.row.timestamp) }}
          </template>
        </el-table-column>
        
        <el-table-column prop="inputType" label="输入类型" width="120">
          <template slot-scope="scope">
            <el-tag :type="getInputTypeTagType(scope.row.inputType)">
              {{ getInputTypeLabel(scope.row.inputType) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="emotion" label="识别结果" min-width="200">
          <template slot-scope="scope">
            <div class="emotion-result">
              <el-tag :type="getEmotionTagType(scope.row.emotion?.predicted_label)" size="large">
                <i :class="getEmotionIcon(scope.row.emotion?.predicted_label)"></i>
                {{ scope.row.emotion?.predicted_label }}
              </el-tag>
              <span class="confidence">
                置信度: {{ (scope.row.emotion?.predicted_probability * 100).toFixed(1) }}%
              </span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="special_detections" label="特殊检测" width="200">
          <template slot-scope="scope">
            <div class="special-detections">
              <el-tag 
                v-if="scope.row.special_detections?.fake_smile?.is_fake_smile"
                type="warning"
                size="small"
              >
                检测到假笑
              </el-tag>
              <el-tag 
                v-if="scope.row.special_detections?.suppressed_emotion?.is_suppressed"
                type="danger"
                size="small"
              >
                检测到压抑情绪
              </el-tag>
              <span v-else class="no-detection">无特殊检测</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="150" fixed="right">
          <template slot-scope="scope">
            <el-button 
              type="primary" 
              size="small"
              @click="viewDetail(scope.row)"
            >
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination-section">
        <el-pagination
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
          :current-page="currentPage"
          :page-sizes="[10, 20, 50, 100]"
          :page-size="pageSize"
          layout="total, sizes, prev, pager, next, jumper"
          :total="filteredRecords.length"
        />
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'History',
  data() {
    return {
      searchKeyword: '',
      isLoading: false,
      currentPage: 1,
      pageSize: 10
    }
  },
  computed: {
    historyRecords() {
      return this.$store.getters.getHistoryRecords || []
    },
    filteredRecords() {
      if (!this.searchKeyword) {
        return this.historyRecords
      }
      
      const keyword = this.searchKeyword.toLowerCase()
      return this.historyRecords.filter(record => {
        const emotion = record.emotion?.predicted_label?.toLowerCase() || ''
        const inputType = this.getInputTypeLabel(record.inputType).toLowerCase()
        const timestamp = this.formatDate(record.timestamp).toLowerCase()
        
        return emotion.includes(keyword) || 
               inputType.includes(keyword) || 
               timestamp.includes(keyword)
      })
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
        '假笑': 'el-icon-info',
        '压抑': 'el-icon-lock'
      }
      return icons[emotion] || 'el-icon-user'
    },
    
    goToUpload() {
      this.$router.push('/upload')
    },
    
    viewDetail(record) {
      this.$store.commit('SET_CURRENT_RESULT', record)
      this.$router.push({
        path: '/result',
        query: { id: record.id }
      })
    },
    
    clearHistory() {
      this.$confirm('确定要清空所有历史记录吗？此操作不可恢复。', '警告', {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(() => {
        this.$store.commit('CLEAR_HISTORY')
        this.$message.success('历史记录已清空')
      }).catch(() => {
      })
    },
    
    handleSizeChange(val) {
      this.pageSize = val
    },
    
    handleCurrentChange(val) {
      this.currentPage = val
    }
  }
}
</script>

<style lang="scss" scoped>
.history {
  .action-bar {
    display: flex;
    align-items: center;
    margin-bottom: 20px;
  }
  
  .empty-state {
    padding: 60px 0;
  }
  
  .emotion-result {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    
    .confidence {
      margin-top: 5px;
      font-size: 12px;
      color: #909399;
    }
  }
  
  .special-detections {
    .no-detection {
      color: #909399;
      font-size: 12px;
    }
    
    ::v-deep .el-tag {
      margin-right: 5px;
      margin-bottom: 5px;
    }
  }
  
  .pagination-section {
    margin-top: 20px;
    text-align: right;
  }
}
</style>
