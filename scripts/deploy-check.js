#!/usr/bin/env node

/**
 * 部署状态检查脚本
 * 检查项目是否准备好部署
 */

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

console.log('🔍 开始检查部署准备状态...\n');

// 检查清单
const checks = [];

// 1. 检查项目结构
checks.push({
  name: '项目结构',
  check: () => {
    const requiredDirs = ['src', 'config', 'tests', '.github/workflows'];
    const requiredFiles = ['package.json', 'vercel.json', '.env.example', 'README.md'];
    
    const missingDirs = requiredDirs.filter(dir => !fs.existsSync(path.join(__dirname, '..', dir)));
    const missingFiles = requiredFiles.filter(file => !fs.existsSync(path.join(__dirname, '..', file)));
    
    if (missingDirs.length === 0 && missingFiles.length === 0) {
      return { status: '✅', message: '项目结构完整' };
    } else {
      return { 
        status: '❌', 
        message: `缺少: ${[...missingDirs, ...missingFiles].join(', ')}` 
      };
    }
  }
});

// 2. 检查Git仓库
checks.push({
  name: 'Git仓库',
  check: () => {
    try {
      execSync('git status', { stdio: 'pipe' });
      const remotes = execSync('git remote -v', { stdio: 'pipe' }).toString();
      
      if (remotes.includes('origin')) {
        return { status: '✅', message: 'Git仓库已配置远程' };
      } else {
        return { status: '⚠️', message: 'Git仓库未配置远程，需要: git remote add origin <url>' };
      }
    } catch (error) {
      return { status: '❌', message: 'Git仓库未初始化，需要: git init' };
    }
  }
});

// 3. 检查GitHub Actions配置
checks.push({
  name: 'GitHub Actions',
  check: () => {
    const workflowsDir = path.join(__dirname, '..', '.github/workflows');
    if (!fs.existsSync(workflowsDir)) {
      return { status: '❌', message: '缺少GitHub Actions配置目录' };
    }
    
    const workflows = fs.readdirSync(workflowsDir);
    const requiredWorkflows = ['deploy.yml', 'monitor.yml', 'backup.yml'];
    const missing = requiredWorkflows.filter(wf => !workflows.includes(wf));
    
    if (missing.length === 0) {
      return { status: '✅', message: `GitHub Actions配置完整 (${workflows.length}个工作流)` };
    } else {
      return { status: '⚠️', message: `缺少工作流: ${missing.join(', ')}` };
    }
  }
});

// 4. 检查部署配置
checks.push({
  name: '部署配置',
  check: () => {
    const configs = [];
    
    const vercelPath = path.join(__dirname, '..', 'vercel.json');
    if (fs.existsSync(vercelPath)) {
      try {
        const vercelConfig = JSON.parse(fs.readFileSync(vercelPath, 'utf8'));
        configs.push('Vercel配置正常');
      } catch (e) {
        configs.push('Vercel配置JSON格式错误');
      }
    } else {
      configs.push('缺少vercel.json');
    }
    
    const netlifyPath = path.join(__dirname, '..', 'netlify.toml');
    if (fs.existsSync(netlifyPath)) {
      configs.push('Netlify配置正常');
    } else {
      configs.push('缺少netlify.toml');
    }
    
    const envExamplePath = path.join(__dirname, '..', '.env.example');
    if (fs.existsSync(envExamplePath)) {
      configs.push('环境变量模板正常');
    } else {
      configs.push('缺少.env.example');
    }
    
    const errors = configs.filter(c => c.includes('缺少') || c.includes('错误'));
    if (errors.length === 0) {
      return { status: '✅', message: '部署配置完整' };
    } else {
      return { status: '⚠️', message: errors.join('; ') };
    }
  }
});

// 5. 检查依赖配置
checks.push({
  name: '依赖配置',
  check: () => {
    const packagePath = path.join(__dirname, '..', 'package.json');
    const requirementsPath = path.join(__dirname, '..', 'requirements.txt');
    
    if (fs.existsSync(packagePath)) {
      try {
        const pkg = JSON.parse(fs.readFileSync(packagePath, 'utf8'));
        const hasScripts = pkg.scripts && Object.keys(pkg.scripts).length > 0;
        const hasDeps = (pkg.dependencies && Object.keys(pkg.dependencies).length > 0) || 
                       (pkg.devDependencies && Object.keys(pkg.devDependencies).length > 0);
        
        if (hasScripts && hasDeps) {
          return { status: '✅', message: '依赖配置完整' };
        } else {
          return { status: '⚠️', message: '依赖或脚本配置不完整' };
        }
      } catch (e) {
        return { status: '❌', message: 'package.json格式错误' };
      }
    } else if (fs.existsSync(requirementsPath)) {
      const requirements = fs.readFileSync(requirementsPath, 'utf8');
      if (requirements.trim().length > 0) {
        return { status: '✅', message: 'Python依赖配置完整' };
      } else {
        return { status: '⚠️', message: 'requirements.txt为空' };
      }
    } else {
      return { status: '⚠️', message: '未找到依赖配置文件' };
    }
  }
});

// 6. 检查文档
checks.push({
  name: '项目文档',
  check: () => {
    const requiredDocs = ['README.md', 'DEPLOYMENT_SETUP.md'];
    const existingDocs = requiredDocs.filter(doc => fs.existsSync(path.join(__dirname, '..', doc)));
    
    if (existingDocs.length === requiredDocs.length) {
      return { status: '✅', message: '项目文档完整' };
    } else {
      const missing = requiredDocs.filter(doc => !existingDocs.includes(doc));
      return { status: '⚠️', message: `缺少文档: ${missing.join(', ')}` };
    }
  }
});

// 7. 检查测试
checks.push({
  name: '测试配置',
  check: () => {
    const testsPath = path.join(__dirname, '..', 'tests');
    const packagePath = path.join(__dirname, '..', 'package.json');
    
    if (fs.existsSync(testsPath) && fs.readdirSync(testsPath).length > 0) {
      return { status: '✅', message: '测试文件存在' };
    } else if (fs.existsSync(packagePath)) {
      try {
        const pkg = JSON.parse(fs.readFileSync(packagePath, 'utf8'));
        if (pkg.scripts && pkg.scripts.test) {
          return { status: '✅', message: '测试脚本配置正常' };
        }
      } catch (e) {
        // 忽略错误
      }
    }
    return { status: '⚠️', message: '测试配置不完整' };
  }
});

// 执行检查
let passed = 0;
let warnings = 0;
let failed = 0;

console.log('📋 部署准备检查清单:\n');

checks.forEach((check, index) => {
  const result = check.check();
  console.log(`${index + 1}. ${check.name}: ${result.status} ${result.message}`);
  
  if (result.status === '✅') passed++;
  else if (result.status === '⚠️') warnings++;
  else if (result.status === '❌') failed++;
});

console.log('\n📊 检查结果汇总:');
console.log(`✅ 通过: ${passed}`);
console.log(`⚠️ 警告: ${warnings}`);
console.log(`❌ 失败: ${failed}`);

// 总体评估
if (failed === 0 && warnings === 0) {
  console.log('\n🎉 项目已完全准备好部署！');
  console.log('下一步:');
  console.log('1. 创建GitHub仓库: git remote add origin <url>');
  console.log('2. 推送代码: git push -u origin main');
  console.log('3. 配置GitHub Secrets');
  console.log('4. 部署到Vercel');
} else if (failed === 0) {
  console.log('\n⚠️ 项目基本准备好部署，但有警告需要关注');
  console.log('建议先解决警告问题再部署');
} else {
  console.log('\n❌ 项目未准备好部署，需要解决失败项');
  console.log('请根据上述检查结果修复问题');
}

// 生成检查报告
const report = {
  timestamp: new Date().toISOString(),
  checks: checks.map(check => ({
    name: check.name,
    result: check.check()
  })),
  summary: {
    passed,
    warnings,
    failed,
    ready: failed === 0
  }
};

// 保存报告
const reportDir = path.join(__dirname, '..', 'reports');
if (!fs.existsSync(reportDir)) {
  fs.mkdirSync(reportDir, { recursive: true });
}

const reportFile = path.join(reportDir, `deploy-check-${Date.now()}.json`);
fs.writeFileSync(reportFile, JSON.stringify(report, null, 2));
console.log(`\n📄 检查报告已保存: ${reportFile}`);