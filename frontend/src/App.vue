<template>
  <div id="app">
    <el-container>
      <el-header class="app-header">
        <div class="header-content">
          <div class="logo">
            <i class="el-icon-video-camera"></i>
            <span>多模态音视频情感识别系统</span>
          </div>
          <div class="header-nav">
            <el-menu 
              :default-active="activeMenu" 
              mode="horizontal" 
              background-color="transparent"
              text-color="#fff"
              active-text-color="#409EFF"
              router
            >
              <el-menu-item index="/">
                <i class="el-icon-home"></i>
                <span slot="title">首页</span>
              </el-menu-item>
              <el-menu-item index="/upload">
                <i class="el-icon-upload"></i>
                <span slot="title">文件上传</span>
              </el-menu-item>
              <el-menu-item index="/recording">
                <i class="el-icon-video-play"></i>
                <span slot="title">实时录制</span>
              </el-menu-item>
              <el-menu-item index="/history">
                <i class="el-icon-document"></i>
                <span slot="title">历史记录</span>
              </el-menu-item>
            </el-menu>
          </div>
        </div>
      </el-header>
      <el-main class="app-main">
        <router-view />
      </el-main>
      <el-footer class="app-footer">
        <div class="footer-content">
          <p>基于多模态深度学习的音视频情感识别系统</p>
          <p class="tech-stack">
            技术栈: CNN | 3DCNN | LSTM | Transformer | 注意力机制 | 特征拼接
          </p>
        </div>
      </el-footer>
    </el-container>
  </div>
</template>

<script>
export default {
  name: 'App',
  computed: {
    activeMenu() {
      return this.$route.path
    }
  }
}
</script>

<style lang="scss">
#app {
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.el-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.app-header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 0;
  height: 60px;
  line-height: 60px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
  z-index: 1000;

  .header-content {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 20px;
    height: 100%;

    .logo {
      display: flex;
      align-items: center;
      color: #fff;
      font-size: 20px;
      font-weight: bold;

      i {
        margin-right: 10px;
        font-size: 24px;
      }
    }

    .header-nav {
      height: 100%;

      .el-menu {
        border-bottom: none;
        height: 100%;
        display: flex;
        align-items: center;

        .el-menu-item {
          border-bottom: none;
          height: 60px;
          line-height: 60px;

          &.is-active {
            background-color: rgba(255, 255, 255, 0.1);
          }

          &:hover {
            background-color: rgba(255, 255, 255, 0.15);
          }
        }
      }
    }
  }
}

.app-main {
  flex: 1;
  padding: 20px;
  background-color: #f5f7fa;
  overflow-y: auto;
}

.app-footer {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  height: 80px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  text-align: center;

  .footer-content {
    p {
      margin: 5px 0;
      font-size: 14px;
    }

    .tech-stack {
      font-size: 12px;
      opacity: 0.8;
    }
  }
}

.page-container {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

  .page-title {
    font-size: 24px;
    font-weight: bold;
    color: #303133;
    margin-bottom: 20px;
    padding-bottom: 15px;
    border-bottom: 2px solid #667eea;
  }
}

.card-wrapper {
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  margin-bottom: 20px;

  .card-title {
    font-size: 18px;
    font-weight: 600;
    color: #303133;
    margin-bottom: 15px;
    display: flex;
    align-items: center;

    i {
      margin-right: 8px;
      color: #667eea;
    }
  }
}

.action-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border: none;
  color: #fff;
  transition: all 0.3s;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
  }
}

.success-btn {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  border: none;
  color: #fff;
}

.warning-btn {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  border: none;
  color: #fff;
}
</style>
