/**
 * 数据可视化组件 - ECharts 增强版
 *
 * 包含以下图表:
 * 1. 学习趋势 - 面积折线图（行测、申论、复盘多条线）
 * 2. 模块正确率 - 横向柱状图
 * 3. 能力画像 - 雷达图
 * 4. 行测模块正确率雷达图
 * 5. 知识库分类分布 - 饼图
 * 6. 训练日历热力图
 */

import React, { useEffect, useMemo } from 'react';
import ReactEChartsCore from 'echarts-for-react/lib/core';
import * as echarts from 'echarts/core';
import { LineChart, BarChart, PieChart, RadarChart } from 'echarts/charts';
import {
  GridComponent, TooltipComponent, TitleComponent, LegendComponent,
  ToolboxComponent, VisualMapComponent, CalendarComponent
} from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';

// 注册必要的 ECharts 组件（按需加载，减小打包体积）
echarts.use([
  LineChart, BarChart, PieChart, RadarChart,
  GridComponent, TooltipComponent, TitleComponent, LegendComponent,
  ToolboxComponent, VisualMapComponent, CalendarComponent,
  CanvasRenderer
]);

// ---- 颜色主题 ----
const THEME = {
  primary: '#3157d5',
  primaryLight: '#5b7de6',
  success: '#52c41a',
  warning: '#faad14',
  danger: '#f5222d',
  info: '#1890ff',
  purple: '#722ed1',
  cyan: '#13c2c2',
  pink: '#eb2f96',
  chart: ['#3157d5', '#52c41a', '#faad14', '#f5222d', '#1890ff', '#722ed1', '#13c2c2', '#eb2f96'],
  area: ['rgba(49,87,213,0.15)', 'rgba(82,196,26,0.12)', 'rgba(250,173,20,0.12)'],
};

const CHART_HEIGHT = 380;

// ---- 工具函数 ----
function formatDate(d) {
  if (!d) return '';
  const s = String(d);
  return s.length >= 10 ? s.slice(5, 10) : s;
}

// ============================================================
// 1. 学习趋势折线图（多系列面积图）
// ============================================================
export function LearningTrendChart({ data }) {
  const option = useMemo(() => {
    if (!data?.trend?.length) return null;

    const dates = data.trend.map(t => formatDate(t.date || t.name));
    const lineColors = [THEME.primary, THEME.success, THEME.warning];

    return {
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(255,255,255,0.95)',
        borderColor: '#e8e8e8',
        borderWidth: 1,
        textStyle: { color: '#333', fontSize: 12 },
        formatter: (params) => {
          const date = params[0]?.axisValue || '';
          let html = `<strong>${date}</strong><br/>`;
          params.forEach(p => {
            html += `<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${p.color};margin-right:6px;"></span>${p.seriesName}: ${p.value}<br/>`;
          });
          return html;
        }
      },
      legend: {
        data: ['行测训练', '申论提交', '复盘记录'],
        bottom: 0,
        icon: 'circle',
        itemWidth: 8,
        itemHeight: 8,
      },
      grid: { top: 20, right: 20, bottom: 40, left: 50 },
      xAxis: {
        type: 'category',
        data: dates,
        axisLabel: {
          fontSize: 11,
          interval: Math.max(0, Math.floor(dates.length / 15) - 1),
          rotate: dates.length > 20 ? 45 : 0,
        },
        axisLine: { lineStyle: { color: '#e8e8e8' } },
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        splitLine: { lineStyle: { color: '#f5f5f5', type: 'dashed' } },
        axisLabel: { fontSize: 11 },
      },
      series: [
        {
          name: '行测训练',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: { width: 2.5, color: THEME.primary },
          areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: THEME.area[0] },
            { offset: 1, color: 'rgba(49,87,213,0.02)' },
          ])},
          data: data.trend.map(t => t.xingce_count || 0),
        },
        {
          name: '申论提交',
          type: 'line',
          smooth: true,
          symbol: 'diamond',
          symbolSize: 6,
          lineStyle: { width: 2.5, color: THEME.success },
          areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: THEME.area[1] },
            { offset: 1, color: 'rgba(82,196,26,0.02)' },
          ])},
          data: data.trend.map(t => t.shenlun_count || 0),
        },
        {
          name: '复盘记录',
          type: 'line',
          smooth: true,
          symbol: 'triangle',
          symbolSize: 6,
          lineStyle: { width: 2.5, color: THEME.warning },
          areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: THEME.area[2] },
            { offset: 1, color: 'rgba(250,173,20,0.02)' },
          ])},
          data: data.trend.map(t => t.review_count || 0),
        },
      ],
    };
  }, [data]);

  if (!option) return null;
  return (
    <div className="chart-card">
      <h3>📈 学习趋势</h3>
      <ReactEChartsCore
        echarts={echarts}
        option={option}
        style={{ height: CHART_HEIGHT }}
        notMerge
        lazyUpdate
      />
    </div>
  );
}

// ============================================================
// 2. 行测模块正确率横向柱状图
// ============================================================
export function ModuleAccuracyChart({ data }) {
  const option = useMemo(() => {
    if (!data?.length) return null;

    // 按正确率升序排列（从低到高，突出薄弱）
    const sorted = [...data].sort((a, b) => (a.accuracy || 0) - (b.accuracy || 0));
    const names = sorted.map(d => d.name || d.module || '未知');
    const values = sorted.map(d => +(d.accuracy || 0).toFixed(1));

    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: (params) => {
          const p = params[0];
          const raw = sorted[p.dataIndex];
          return `<strong>${p.name}</strong><br/>
                  正确率: ${p.value}%<br/>
                  总题数: ${raw.total || 0}<br/>
                  正确数: ${raw.correct || 0}`;
        }
      },
      grid: { top: 10, right: 30, bottom: 10, left: 120 },
      xAxis: {
        type: 'value',
        max: 100,
        axisLabel: { formatter: '{value}%', fontSize: 11 },
        splitLine: { lineStyle: { color: '#f5f5f5', type: 'dashed' } },
      },
      yAxis: {
        type: 'category',
        data: names,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { fontSize: 12, fontWeight: 500 },
      },
      series: [{
        type: 'bar',
        data: values.map((v, i) => ({
          value: v,
          itemStyle: {
            color: v < 50 ? THEME.danger : v < 70 ? THEME.warning : v < 85 ? THEME.primary : THEME.success,
            borderRadius: [0, 4, 4, 0],
          }
        })),
        barWidth: 22,
        label: {
          show: true,
          position: 'right',
          formatter: '{c}%',
          fontSize: 12,
          fontWeight: 600,
        },
      }],
    };
  }, [data]);

  if (!option) return null;
  return (
    <div className="chart-card">
      <h3>📊 模块正确率</h3>
      <ReactEChartsCore
        echarts={echarts}
        option={option}
        style={{ height: Math.max(CHART_HEIGHT, data.length * 36 + 60) }}
        notMerge
        lazyUpdate
      />
    </div>
  );
}

// ============================================================
// 3. 能力画像雷达图（行测多维度）
// ============================================================
export function AbilityRadarChart({ data }) {
  const option = useMemo(() => {
    if (!data?.length) return null;

    return {
      tooltip: {
        backgroundColor: 'rgba(255,255,255,0.95)',
        borderColor: '#e8e8e8',
        borderWidth: 1,
        formatter: (params) => {
          const p = params[0];
          let html = `<strong>${p.seriesName}</strong><br/>`;
          p.value.forEach((v, i) => {
            html += `${data[i].label}: ${v}分<br/>`;
          });
          return html;
        }
      },
      radar: {
        indicator: data.map(d => ({ name: d.label, max: 100 })),
        shape: 'polygon',
        splitNumber: 5,
        axisName: {
          color: '#555',
          fontSize: 12,
          fontWeight: 500,
        },
        splitLine: { lineStyle: { color: 'rgba(0,0,0,0.08)' } },
        splitArea: {
          areaStyle: {
            color: ['rgba(49,87,213,0.02)', 'rgba(49,87,213,0.04)',
                    'rgba(49,87,213,0.02)', 'rgba(49,87,213,0.04)',
                    'rgba(49,87,213,0.02)']
          }
        },
        axisLine: { lineStyle: { color: 'rgba(0,0,0,0.08)' } },
      },
      series: [{
        type: 'radar',
        data: [{
          value: data.map(d => d.value || 0),
          name: '当前能力',
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(49,87,213,0.4)' },
              { offset: 1, color: 'rgba(49,87,213,0.1)' },
            ])
          },
          lineStyle: { color: THEME.primary, width: 2.5 },
          itemStyle: { color: THEME.primary },
        }],
      }],
    };
  }, [data]);

  if (!option) return null;
  return (
    <div className="chart-card">
      <h3>🎯 能力画像</h3>
      <ReactEChartsCore
        echarts={echarts}
        option={option}
        style={{ height: CHART_HEIGHT }}
        notMerge
        lazyUpdate
      />
    </div>
  );
}

// ============================================================
// 4. 面试评分雷达图（非语言行为）
// ============================================================
export function InterviewRadarChart({ data }) {
  const option = useMemo(() => {
    if (!data?.length) return null;

    return {
      tooltip: {
        backgroundColor: 'rgba(255,255,255,0.95)',
        borderColor: '#e8e8e8',
        borderWidth: 1,
        formatter: (params) => {
          const p = params[0];
          let html = `<strong>非语言行为评分</strong><br/>`;
          p.value.forEach((v, i) => {
            html += `${data[i].label}: ${v}分<br/>`;
          });
          return html;
        }
      },
      radar: {
        indicator: data.map(d => ({ name: d.label, max: 100 })),
        radius: '65%',
        shape: 'polygon',
        splitNumber: 4,
        axisName: { color: '#555', fontSize: 11 },
        splitLine: { lineStyle: { color: 'rgba(0,0,0,0.06)' } },
        splitArea: {
          areaStyle: { color: ['rgba(114,46,209,0.02)', 'rgba(114,46,209,0.04)'] }
        },
        axisLine: { lineStyle: { color: 'rgba(0,0,0,0.06)' } },
      },
      series: [{
        type: 'radar',
        data: [{
          value: data.map(d => Math.min(100, Math.max(0, d.value || 0))),
          name: '非语言行为',
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(114,46,209,0.35)' },
              { offset: 1, color: 'rgba(114,46,209,0.08)' },
            ])
          },
          lineStyle: { color: THEME.purple, width: 2 },
          itemStyle: { color: THEME.purple },
        }],
      }],
    };
  }, [data]);

  if (!option) return null;
  return (
    <ReactEChartsCore
      echarts={echarts}
      option={option}
      style={{ height: 280, width: '100%' }}
      notMerge
      lazyUpdate
    />
  );
}

// ============================================================
// 5. 面试评分趋势折线图
// ============================================================
export function InterviewTrendChart({ data }) {
  const option = useMemo(() => {
    if (!data?.length) return null;

    const dates = data.map(d => formatDate(d.date || d.created_at));
    const scores = data.map(d => +(d.score || d.total_score || 0).toFixed(1));
    const textScores = data.map(d => +(d.text_score || 0).toFixed(1));
    const videoScores = data.map(d => +(d.video_score || 0).toFixed(1));

    const hasVideo = videoScores.some(v => v > 0);

    return {
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(255,255,255,0.95)',
        borderColor: '#e8e8e8',
        borderWidth: 1,
        formatter: (params) => {
          const date = params[0]?.axisValue || '';
          let html = `<strong>${date}</strong><br/>`;
          params.forEach(p => {
            html += `<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:${p.color};margin-right:6px;"></span>${p.seriesName}: ${p.value}分<br/>`;
          });
          return html;
        }
      },
      legend: {
        data: hasVideo ? ['综合评分', '文本评分', '视频评分'] : ['综合评分', '文本评分'],
        bottom: 0,
        icon: 'circle',
        itemWidth: 8,
        itemHeight: 8,
      },
      grid: { top: 15, right: 20, bottom: 35, left: 50 },
      xAxis: {
        type: 'category',
        data: dates,
        axisLabel: { fontSize: 11 },
        axisLine: { lineStyle: { color: '#e8e8e8' } },
      },
      yAxis: {
        type: 'value',
        min: 0,
        max: 100,
        splitLine: { lineStyle: { color: '#f5f5f5', type: 'dashed' } },
        axisLabel: { formatter: '{value}分', fontSize: 11 },
      },
      series: [
        {
          name: '综合评分',
          type: 'line',
          smooth: true,
          symbol: 'circle',
          symbolSize: 8,
          lineStyle: { width: 3, color: THEME.primary },
          itemStyle: { color: THEME.primary },
          data: scores,
        },
        {
          name: '文本评分',
          type: 'line',
          smooth: true,
          symbol: 'diamond',
          symbolSize: 6,
          lineStyle: { width: 2, color: THEME.success },
          itemStyle: { color: THEME.success },
          data: textScores,
        },
        ...(hasVideo ? [{
          name: '视频评分',
          type: 'line',
          smooth: true,
          symbol: 'triangle',
          symbolSize: 6,
          lineStyle: { width: 2, color: THEME.purple },
          itemStyle: { color: THEME.purple },
          data: videoScores,
        }] : []),
      ],
    };
  }, [data]);

  if (!option) return null;
  return (
    <ReactEChartsCore
      echarts={echarts}
      option={option}
      style={{ height: 260, width: '100%' }}
      notMerge
      lazyUpdate
    />
  );
}

// ============================================================
// 6. 知识库分类分布饼图
// ============================================================
export function KnowledgeCategoryChart({ data }) {
  const option = useMemo(() => {
    if (!data?.length) return null;

    const total = data.reduce((s, d) => s + (d.value || 0), 0);

    return {
      tooltip: {
        trigger: 'item',
        formatter: (params) => {
          const pct = ((params.value / total) * 100).toFixed(1);
          return `<strong>${params.name}</strong><br/>数量: ${params.value}<br/>占比: ${pct}%`;
        }
      },
      legend: {
        orient: 'vertical',
        right: 10,
        top: 20,
        itemWidth: 10,
        itemHeight: 10,
        textStyle: { fontSize: 12 },
      },
      series: [{
        type: 'pie',
        radius: ['30%', '55%'],
        center: ['35%', '50%'],
        avoidLabelOverlap: true,
        itemStyle: {
          borderRadius: 4,
          borderColor: '#fff',
          borderWidth: 2,
        },
        label: {
          show: true,
          formatter: (params) => `${params.name}`,
          fontSize: 11,
        },
        emphasis: {
          label: { show: true, fontSize: 14, fontWeight: 600 },
          itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.15)' },
        },
        data: data.map((d, i) => ({
          value: d.value || 0,
          name: d.name || '未知',
          itemStyle: { color: THEME.chart[i % THEME.chart.length] },
        })),
      }],
    };
  }, [data]);

  if (!option) return null;
  return (
    <div className="chart-card">
      <h3>📚 知识库分类分布</h3>
      <ReactEChartsCore
        echarts={echarts}
        option={option}
        style={{ height: CHART_HEIGHT }}
        notMerge
        lazyUpdate
      />
    </div>
  );
}

// ============================================================
// 7. 学习总览统计卡片
// ============================================================
function StatCard({ label, value, icon, color }) {
  return (
    <div className="stat-card" style={{ borderLeftColor: color || THEME.primary }}>
      <div className="stat-icon" style={{ color: color || THEME.primary }}>{icon}</div>
      <div className="stat-body">
        <div className="stat-value">{value ?? '-'}</div>
        <div className="stat-label">{label}</div>
      </div>
    </div>
  );
}

// ============================================================
// 8. 综合数据看板
// ============================================================
export function DataDashboard({ stats, trend, moduleStats }) {
  const radarData = useMemo(() => {
    if (!moduleStats?.module_overview?.length) return null;
    return moduleStats.module_overview.map(m => ({
      label: m.name || m.module || '未知',
      value: m.accuracy || 0,
    }));
  }, [moduleStats]);

  return (
    <div className="data-dashboard-echarts">
      {/* 总览卡片 */}
      <div className="stats-overview">
        <StatCard
          label="知识库条目"
          value={stats?.total || 0}
          icon="📚"
          color={THEME.primary}
        />
        <StatCard
          label="行测训练次数"
          value={trend?.summary?.total_xingce || 0}
          icon="📝"
          color={THEME.success}
        />
        <StatCard
          label="平均正确率"
          value={trend?.summary?.avg_accuracy ? `${trend.summary.avg_accuracy}%` : '-'}
          icon="🎯"
          color={trend?.summary?.avg_accuracy > 70 ? THEME.success : (trend?.summary?.avg_accuracy > 50 ? THEME.warning : THEME.danger)}
        />
        <StatCard
          label="申论提交次数"
          value={trend?.summary?.total_shenlun || 0}
          icon="✍️"
          color={THEME.info}
        />
      </div>

      {/* 第一行：学习趋势 + 能力雷达 */}
      <div className="chart-row">
        <div className="chart-col chart-col-7">
          <LearningTrendChart data={trend} />
        </div>
        <div className="chart-col chart-col-5">
          {radarData ? <AbilityRadarChart data={radarData} /> : (
            <div className="chart-card">
              <h3>🎯 能力画像</h3>
              <div className="empty" style={{height: CHART_HEIGHT - 60, display:'flex',alignItems:'center',justifyContent:'center'}}>暂无数据</div>
            </div>
          )}
        </div>
      </div>

      {/* 第二行：模块正确率 + 知识库分类 */}
      <div className="chart-row">
        <div className="chart-col chart-col-6">
          <ModuleAccuracyChart data={moduleStats?.module_stats || []} />
        </div>
        <div className="chart-col chart-col-6">
          <KnowledgeCategoryChart data={stats?.category_distribution || []} />
        </div>
      </div>
    </div>
  );
}

export default DataDashboard;
