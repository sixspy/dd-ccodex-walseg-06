window.WalsegDecodeBench = {
  name: "WalsegDecodeBench",
  props: { faults: Array },
  data() {
    return { pages: [], busy: false, typeUnregPages: [], disposition: "" };
  },
  computed: {
    hasTypeUnreg() {
      return this.pages.some(p => !p.ok && p.error_code === "TYPE_UNREG");
    }
  },
  methods: {
    async preview() {
      const file = this.$refs.sample.files[0];
      if (!file) return;
      const fd = new FormData(); fd.append("file", file);
      this.busy = true;
      try {
        const res = await fetch("/api/decode/preview", { method: "POST", body: fd, credentials: "include" });
        const data = await res.json();
        this.pages = data.pages || [];
        this.typeUnregPages = data.type_unreg_pages || [];
        this.disposition = data.disposition || "";
      } finally { this.busy = false; }
    }
  },
  template: `
  <section class="panel">
    <h2>解码预览与页型故障表</h2>
    <div class="form-row">
      <label>样本页文件<input type="file" ref="sample"/></label>
      <button class="btn" :disabled="busy" @click="preview">扫页预览</button>
    </div>
    <p v-if="disposition" class="muted">未登记记录类型落库口径：<strong>{{ disposition === 'hard_reject' ? '甲路径 · 无状态硬拒（正式卷零增、隔离廊不留载荷）' : disposition }}</strong></p>
    <p v-if="hasTypeUnreg" class="tag-bad" style="padding:8px;border:1px solid currentColor;margin:8px 0">
      检出 {{ typeUnregPages.length }} 页携带未挂号 TLV 类型码（页序 {{ typeUnregPages.join(', ') }}）：
      解码栏禁止绿态，投喂时按 TYPE_UNREG 当场硬拒，仅递增拒译台账。
    </p>
    <div class="grid-two">
      <div>
        <h3 class="muted">扫页结果</h3>
        <div v-for="p in pages" :key="p.index" class="theme-line-2" style="margin-bottom:8px">
          <span :class="p.ok ? 'tag-ok' : 'tag-bad'">#{{ p.index }}</span>
          <span v-if="p.ok"> LSN {{ p.lsn }} · 记录 {{ p.records.length }}</span>
          <span v-else> {{ p.error_code }}<template v-if="p.error_code === 'TYPE_UNREG'"> · 未登记类型硬拒，不可升格</template></span>
        </div>
      </div>
      <div>
        <h3 class="muted">登记故障</h3>
        <div class="fault-grid">
          <div v-for="f in faults" :key="f.slug" class="fault-card">
            <strong>{{ f.cut_id }}. {{ f.title }}</strong><br/>
            <span class="muted">页型 0x{{ f.page_type.toString(16) }} · {{ f.wired ? '已接' : '空桩' }}</span>
          </div>
        </div>
      </div>
    </div>
    <p class="muted">扫页预览不上账，仅供值班对照 TLV 偏移与错误码。</p>
    <p class="muted">页型故障表通过页型登记表发现，与文件名扫描机制无关。</p>
  </section>`
};
