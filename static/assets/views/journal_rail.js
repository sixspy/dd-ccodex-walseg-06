window.WalsegJournalRail = {
  name: "WalsegJournalRail",
  props: { entries: Array, typeRejects: Object },
  template: `
  <section class="panel">
    <h2>回放日志册</h2>
    <div v-if="typeRejects" class="tag-bad" style="padding:8px;border:1px solid currentColor;margin-bottom:10px">
      未注册类型拒译台账（甲路径 · 无状态硬拒）：累计 <strong>{{ typeRejects.total }}</strong> 页被当场拒译，
      正式段卷零增、隔离廊无坏页载荷。
      <span v-if="typeRejects.breakdown && typeRejects.breakdown.length">
        类型码：<span v-for="b in typeRejects.breakdown" :key="b.rtype" style="margin-right:8px">0x{{ b.rtype.toString(16) }} ×{{ b.rejects }}</span>
      </span>
    </div>
    <p class="muted">检查点、投喂与段切换动作按 LSN 序落账；type_unreg_reject 行只记摘要不存载荷。</p>
    <table v-if="entries.length">
      <thead><tr><th>时间</th><th>卷</th><th>段</th><th>LSN</th><th>动作</th><th>摘要</th></tr></thead>
      <tbody>
        <tr v-for="e in entries" :key="e.id">
          <td>{{ e.created_at }}</td><td>{{ e.volume_id }}</td><td>{{ e.seg_no }}</td>
          <td>{{ e.lsn }}</td>
          <td :class="e.action === 'type_unreg_reject' ? 'tag-bad' : ''">{{ e.action }}</td>
          <td>{{ e.detail }}</td>
        </tr>
      </tbody>
    </table>
    <p v-else class="muted">暂无日志。</p>
    <p class="muted">seed_segment 行来自 fixtures 冷启动；ingest 行摘要含 good/total 页比。</p>
    <p class="muted">回放前须核对 LSN 单调性，检查点页 epoch 与数据页保持一致。</p>
    <p class="muted">未登记类型页按硬拒口径处理，不产生隔离廊留证，等待上游重发合规页流。</p>
  </section>`
};
