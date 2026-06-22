#!/usr/bin/env node
/**
 * GitHub repository search helper for oss research.
 */

import { execSync } from 'child_process';

const GITHUB_API = 'https://api.github.com/search/repositories';

function parseArgs() {
  const args = process.argv.slice(2);
  const options = {
    query: '',
    language: null,
    minStars: 100,
    maxStars: null,
    updatedWithin: 365,
    createdAfter: null,
    sort: 'stars',
    order: 'desc',
    limit: 10,
    output: 'table'
  };

  for (let i = 0; i < args.length; i++) {
    const arg = args[i];
    if (!arg.startsWith('--')) {
      options.query = arg;
    } else if (arg === '--language' || arg === '-l') {
      options.language = args[++i];
    } else if (arg === '--min-stars') {
      options.minStars = parseInt(args[++i], 10);
    } else if (arg === '--max-stars') {
      options.maxStars = parseInt(args[++i], 10);
    } else if (arg === '--updated-within') {
      options.updatedWithin = parseInt(args[++i], 10);
    } else if (arg === '--created-after') {
      options.createdAfter = args[++i];
    } else if (arg === '--sort') {
      options.sort = args[++i];
    } else if (arg === '--order') {
      options.order = args[++i];
    } else if (arg === '--limit' || arg === '-n') {
      options.limit = parseInt(args[++i], 10);
    } else if (arg === '--output' || arg === '-o') {
      options.output = args[++i];
    }
  }

  return options;
}

function buildQuery(options) {
  let query = options.query;

  if (options.language) {
    query += ` language:${options.language}`;
  }
  if (options.minStars) {
    query += ` stars:>=${options.minStars}`;
  }
  if (options.maxStars) {
    query += ` stars:<=${options.maxStars}`;
  }
  if (options.updatedWithin) {
    const date = new Date();
    date.setDate(date.getDate() - options.updatedWithin);
    query += ` pushed:>=${date.toISOString().split('T')[0]}`;
  }
  if (options.createdAfter) {
    query += ` created:>=${options.createdAfter}`;
  }

  return query;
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

async function searchGitHub(query, sort, order, perPage) {
  const url = `${GITHUB_API}?q=${encodeURIComponent(query)}&sort=${sort}&order=${order}&per_page=${perPage}`;
  const cmd = `curl -s ${githubHeaders()} "${url}"`;

  try {
    const data = JSON.parse(execSync(cmd, { encoding: 'utf-8', timeout: 30000 }));
    if (data && data.message) {
      console.error(`GitHub API error: ${data.message}`);
      return null;
    }
    return data;
  } catch (error) {
    console.error('Error calling GitHub API:', error.message);
    return null;
  }
}

function formatDate(dateStr) {
  if (!dateStr) {
    return 'N/A';
  }
  const date = new Date(dateStr);
  const now = new Date();
  const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24));

  if (diffDays === 0) return '今天';
  if (diffDays === 1) return '昨天';
  if (diffDays < 7) return `${diffDays}天前`;
  if (diffDays < 30) return `${Math.floor(diffDays / 7)}周前`;
  if (diffDays < 365) return `${Math.floor(diffDays / 30)}月前`;
  return `${Math.floor(diffDays / 365)}年前`;
}

function formatNumber(num) {
  if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
  if (num >= 1000) return `${(num / 1000).toFixed(1)}k`;
  return `${num}`;
}

function generateTable(repos, query) {
  let output = `## GitHub 候选项目: ${query}\n\n`;
  output += '| 排名 | 项目 | Stars | Forks | 语言 | 更新 | 链接 |\n';
  output += '|------|------|-------|-------|------|------|------|\n';

  repos.forEach((repo, index) => {
    output += `| ${index + 1} | ${repo.full_name} | ${formatNumber(repo.stargazers_count)} | ${formatNumber(repo.forks_count)} | ${repo.language || 'N/A'} | ${formatDate(repo.pushed_at)} | [查看](${repo.html_url}) |\n`;
  });

  return output;
}

function generateJSON(repos, query) {
  return JSON.stringify({
    query,
    timestamp: new Date().toISOString(),
    total_count: repos.length,
    repositories: repos.map((repo, index) => ({
      rank: index + 1,
      full_name: repo.full_name,
      description: repo.description,
      html_url: repo.html_url,
      stargazers_count: repo.stargazers_count,
      forks_count: repo.forks_count,
      language: repo.language,
      pushed_at: repo.pushed_at,
      created_at: repo.created_at,
      topics: repo.topics || [],
      license: repo.license?.name || 'N/A'
    }))
  }, null, 2);
}

function generateCSV(repos) {
  const headers = ['rank', 'full_name', 'description', 'stars', 'forks', 'language', 'updated_at', 'url'];
  let csv = `${headers.join(',')}\n`;

  repos.forEach((repo, index) => {
    const row = [
      index + 1,
      `"${repo.full_name}"`,
      `"${(repo.description || '').replace(/"/g, '""')}"`,
      repo.stargazers_count,
      repo.forks_count,
      repo.language || 'N/A',
      repo.pushed_at,
      repo.html_url
    ];
    csv += `${row.join(',')}\n`;
  });

  return csv;
}

async function main() {
  const options = parseArgs();
  if (!options.query) {
    console.log('用法: node github-search.mjs <关键词> [选项]');
    console.log('  --language, -l     编程语言');
    console.log('  --min-stars        最小 stars 数');
    console.log('  --max-stars        最大 stars 数');
    console.log('  --updated-within   最近 N 天更新');
    console.log('  --created-after    创建日期之后');
    console.log('  --sort             排序方式: stars, updated, forks');
    console.log('  --order            排序顺序: asc, desc');
    console.log('  --limit, -n        返回结果数');
    console.log('  --output, -o       输出格式: table, json, csv');
    process.exit(1);
  }

  const query = buildQuery(options);
  const result = await searchGitHub(query, options.sort, options.order, Math.min(options.limit, 100));

  if (!result || !Array.isArray(result.items)) {
    console.error('GitHub API returned no usable result. If this keeps happening, configure GITHUB_TOKEN and retry.');
    process.exit(1);
  }

  const repos = result.items.slice(0, options.limit);
  if (options.output === 'json') {
    console.log(generateJSON(repos, options.query));
  } else if (options.output === 'csv') {
    console.log(generateCSV(repos));
  } else {
    console.log(generateTable(repos, options.query));
  }
}

main().catch((error) => {
  console.error('错误:', error);
  process.exit(1);
});
