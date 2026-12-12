window.WalsegIngestLane = {
  name: "WalsegIngestLane",
  props: { volumes: Array, selectedVol: String, lastJob: Object },
  emits: ["ingested"],
  data() { return { sourceName: "", strictCrc: true, busy: false, message: "" }; },
  methods: {
    async submit(ev) {
      const file = this.$refs.file.files[0];
      if (!file) { this.message = "请选择段文件"; return; }
      const fd = new FormData();
      fd.append("vol_key", this.selectedVol);
      fd.append("source_name", this.sourceName || file.name);
      fd.append("strict_crc", this.strictCrc ? "true" : "false");
      fd.append("file", file);
      this.busy = true;
      this.message = "";
      try {
        const res = await fetch("/api/ingest/upload", { method: "POST", body: fd, credentials: "include" });
        const data = await res.json();
        if (!data.ok) { this.message = data.message || "投喂失败"; return; }
        this.message = "作业 " + data.outcome.job_key + " 完成";
        this.$emit("ingested", data.outcome);
      } finally { this.busy = false; }
    }
  },
  template: `
  <section class="panel">
    <h2>字节投喂</h2>
    <p class="muted">仅接受页长整数倍的原始段；CRC 严检开启时畸形页进入隔离廊。</p>
    <div class="form-row">
      <label>源名<input v-model="sourceName" placeholder="如 seg-demo-a"/></label>
      <label>严检 CRC<input type="checkbox" v-model="strictCrc"/></label>
      <label>段文件<input type="file" ref="file"/></label>
      <button class="btn" :disabled="busy" @click="submit">开始投喂</button>
    </div>
    <p v-if="message" class="muted">{{ message }}</p>
    <div v-if="lastJob" class="muted">
      最近：{{ lastJob.job_key }} · 好页 {{ lastJob.good_pages }} / 坏页 {{ lastJob.bad_pages }}
      <span v-if="lastJob.quarantined_pages !== undefined"> · 隔离 {{ lastJob.quarantined_pages }}</span>
    </div>
    <div v-if="lastJob && lastJob.type_unreg_rejects" class="tag-bad" style="padding:8px;border:1px solid currentColor;margin-top:8px">
      未登记记录类型硬拒 {{ lastJob.type_unreg_rejects }} 页（甲路径 · 无状态硬拒）：
      正式段卷零增、隔离廊不保存坏页载荷，仅递增拒译台账等待上游重发。
      <div v-if="lastJob.rtype_breakdown && lastJob.rtype_breakdown.length" style="margin-top:4px">
        类型码：<span v-for="b in lastJob.rtype_breakdown" :key="b.rtype" style="margin-right:8px">0x{{ b.rtype.toString(16) }} ×{{ b.rejects }}</span>
      </div>
    </div>
    <ul class="muted" style="margin-top:10px;padding-left:18px">
      <li>段文件须为 512 字节整数倍，否则上传直接被拒。</li>
      <li>严检 CRC 开启时单页校验失败会记入隔离廊。</li>
      <li>配额按好页递增，超限时段卷将拒绝新投喂。</li>
      <li>未挂号 TLV 类型码（含 0x00/0xFF）当场硬拒，不进正式卷也不进隔离廊，只记拒译数。</li>
    </ul>
  </section>`
};
