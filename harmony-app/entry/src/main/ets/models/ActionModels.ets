export interface EvidenceItem {
  field_name: string;
  quote: string;
  source: string;
  start: number;
  end: number;
}

export interface ActionItem {
  id: string;
  title: string;
  source: string;
  raw_content: string;
  created_at: string;
  due_at?: string;
  location?: string;
  materials: string[];
  confidence: number;
  evidence: EvidenceItem[];
  clarification_questions: string[];
  warnings: string[];
  status: string;
}

export const demoAction: ActionItem = {
  id: 'demo-001',
  title: '提交 C4-AI 初赛作品',
  source: '竞赛通知截图',
  raw_content: '2026年7月26日 24:00 初赛报名/提交作品截止',
  created_at: '2026-07-22T10:00:00',
  due_at: '2026-07-27T00:00:00',
  materials: ['创意描述', '设计稿', '作品介绍文档'],
  confidence: 0.93,
  evidence: [{
    field_name: 'due_at',
    quote: '2026年7月26日 24:00',
    source: '竞赛通知截图',
    start: 0,
    end: 20
  }],
  clarification_questions: [],
  warnings: ['距离截止时间不足 5 天，建议今天完成初稿。'],
  status: 'pending_confirmation'
}
