#!/usr/bin/env node
/**
 * GitHub repository detail helper for oss research.
 */

import { execSync } from 'child_process';

const GITHUB_API = 'https://api.github.com/repos';

function parseArgs() {
  const args = process.argv.slice(2);
  return args.length >= 1 ? args[0] : null;
}

function githubHeaders() {
  const headers = [
    '-H "Accept: application/vnd.github.v3+json"',
    '-H "User-Agent: oss-research-skill"'
  ];

  if (process.env.GITHUB_TOKEN) {
    headers.push(`-H "Authorization: token ${process.env.GITHUB_TOKEN}"`);
  }

  return headers.join(' ');
}

async function fetchJson(url) {
  const cmd = `curl -s ${githubHeaders()} "${url}"`;
  try {
    const data = JSON.parse(execSync(cmd, { encoding: 'utf-8', timeout: 30000 }));
    if (data && data.message) {
      return { error: data.message, raw: data };
    }
    return data;
  } catch (error) {
    console.error('Error fetching GitHub data:', error.message);
    return null;
  }
}

function formatDate(dateStr) {
  if (!dateStr) {
    return 'N/A';
  }
  return new Date(dateStr).toLocaleDateString('zh-CN');
}

function formatNumber(num) {
  if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
  if (num >= 1000) return `${(num / 1000).toFixed(1)}k`;
  return `${num}`;
}

function getActivityLevel(pushedAt) {
  const days = Math.floor((new Date() - new Date(pushedAt)) / (1000 * 60 * 60 * 24));
  if (days <= 7) return '非常活跃';
  if (days <= 30) return '活跃';
  if (days <= 90) return '一般';
  return '不活跃';
}

function generateReport(repo, contributors) {
  let output = `## 项目详情: ${repo.full_name}\n\n`;
  output += `- 名称: ${repo.name}\n`;
  output += `- 描述: ${repo.description || '无描述'}\n`;
  output += `- 标签: ${repo.topics?.join(', ') || '无标签'}\n`;
  output += `- Stars: ${formatNumber(repo.stargazers_count)}\n`;
  output += `- Forks: ${formatNumber(repo.forks_count)}\n`;
  output += `- Open Issues: ${repo.open_issues_count}\n`;
  output += `- 主要语言: ${repo.language || 'N/A'}\n`;
  output += `- 许可证: ${repo.license?.name || 'N/A'}\n`;
  output += `- 最后提交: ${formatDate(repo.pushed_at)} (${getActivityLevel(repo.pushed_at)})\n`;
  output += `- 创建时间: ${formatDate(repo.created_at)}\n`;
  output += `- 默认分支: ${repo.default_branch}\n`;
  output += `- 仓库: ${repo.html_url}\n`;
  if (repo.homepage) {
    output += `- 主页: ${repo.homepage}\n`;
  }
  if (contributors && contributors.length > 0) {
    output += `- 主要贡献者: ${contributors.slice(0, 5).map((c) => c.login).join(', ')}\n`;
  }
  return output;
}

async function main() {
  const repoFullName = parseArgs();
  if (!repoFullName || !repoFullName.includes('/')) {
    console.log('用法: node repo-detail.mjs <owner/repo>');
    process.exit(1);
  }

  const repo = await fetchJson(`${GITHUB_API}/${repoFullName}`);
  if (!repo) {
    console.error('仓库不存在或无法访问');
    process.exit(1);
  }
  if (repo.error) {
    console.error(`GitHub API error: ${repo.error}`);
    console.error('请配置 GITHUB_TOKEN 后重试，或稍后再试。');
    process.exit(1);
  }

  const contributors = await fetchJson(`${GITHUB_API}/${repoFullName}/contributors?per_page=10`);
  const contributorList = Array.isArray(contributors) ? contributors : [];
  console.log(generateReport(repo, contributorList));
}

main().catch((error) => {
  console.error('错误:', error);
  process.exit(1);
});
