import React, { useEffect, useRef } from 'react';
import * as echarts from 'echarts';
import type { RadarData } from '../../types';

interface RadarChartProps {
  data: RadarData;
}

const RadarChart: React.FC<RadarChartProps> = ({ data }) => {
  const chartRef = useRef<HTMLDivElement>(null);
  const chartInstance = useRef<echarts.ECharts | null>(null);

  useEffect(() => {
    if (!chartRef.current) return;

    // 初始化图表
    if (!chartInstance.current) {
      chartInstance.current = echarts.init(chartRef.current);
    }

    const option: echarts.EChartsOption = {
      radar: {
        indicator: [
          { name: '岗位匹配度', max: 100 },
          { name: '技术栈完备度', max: 100 },
          { name: '影响力与量化', max: 100 },
          { name: '逻辑与结构', max: 100 },
          { name: '职业化程度', max: 100 },
        ],
        center: ['50%', '55%'],
        radius: '70%',
        axisName: {
          color: '#666',
          fontSize: 14,
        },
        splitArea: {
          areaStyle: {
            color: ['rgba(24, 144, 255, 0.05)', 'rgba(24, 144, 255, 0.1)'],
          },
        },
        splitLine: {
          lineStyle: {
            color: '#e0e0e0',
          },
        },
        axisLine: {
          lineStyle: {
            color: '#d0d0d0',
          },
        },
      },
      series: [
        {
          type: 'radar',
          data: [
            {
              value: [
                data.matching,
                data.tech_stack,
                data.impact,
                data.structure,
                data.professionalism,
              ],
              name: '当前评分',
              areaStyle: {
                color: 'rgba(24, 144, 255, 0.3)',
              },
              lineStyle: {
                color: '#1890ff',
                width: 2,
              },
              itemStyle: {
                color: '#1890ff',
              },
            },
          ],
          animationDuration: 1000,
          animationEasing: 'cubicOut',
        },
      ],
    };

    chartInstance.current.setOption(option);

    // 响应式调整
    const handleResize = () => {
      chartInstance.current?.resize();
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
    };
  }, [data]);

  return <div ref={chartRef} style={{ width: '100%', height: '400px' }} />;
};

export default RadarChart;
