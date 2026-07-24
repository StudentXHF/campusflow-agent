import { ActionItem, demoAction, EvidenceItem, statusLabel } from '../models/ActionModels';
import { CampusFlowApi } from '../services/CampusFlowApi';

@Entry
@Component
struct Index {
  @State private inputText: string =
    '竞赛初赛提交\n截止：2026年7月26日 24:00\n材料：创意描述、设计稿、作品介绍文档';
  @State private action: ActionItem = demoAction;
  @State private actions: ActionItem[] = [demoAction];
  @State private loading: boolean = false;
  @State private message: string = '离线 Mock 已就绪；连接服务后自动切换为真实数据';
  @State private showEvidence: boolean = true;
  @State private clarificationDue: string = '2026-07-26T18:00:00';
  private api: CampusFlowApi = new CampusFlowApi();

  aboutToAppear(): void {
    this.refreshActions();
  }

  private async refreshActions(): Promise<void> {
    try {
      const values = await this.api.listActions();
      if (values.length > 0) {
        this.actions = values;
        this.action = values[0];
        this.message = `已同步 ${values.length} 条行动卡`;
      }
    } catch (_) {
      this.actions = [this.action];
    }
  }

  private formatDate(value?: string): string {
    if (!value) {
      return '等待补充';
    }
    return value.replace('T', ' ').slice(0, 16);
  }

  private async capture(): Promise<void> {
    if (this.loading) {
      return;
    }
    if (this.inputText.trim().length < 2) {
      this.message = '请先粘贴一条通知';
      return;
    }
    this.loading = true;
    try {
      this.action = await this.api.capture(this.inputText);
      this.message = 'Agent 已生成带证据的行动卡';
      await this.refreshActions();
    } catch (_) {
      this.action = demoAction;
      this.actions = [demoAction];
      this.message = '服务暂不可用，已切换到安全 Mock 演示';
    } finally {
      this.loading = false;
    }
  }

  private async clarify(): Promise<void> {
    if (!this.clarificationDue.trim()) {
      this.message = '请补充明确的日期时间';
      return;
    }
    this.loading = true;
    try {
      this.action = await this.api.clarify(this.action.id, this.clarificationDue.trim());
      this.message = '澄清信息已写入证据链，请继续确认';
      await this.refreshActions();
    } catch (_) {
      this.message = '澄清提交失败，请检查服务地址和时间格式';
    } finally {
      this.loading = false;
    }
  }

  private async confirm(): Promise<void> {
    this.loading = true;
    try {
      this.action = await this.api.confirm(this.action.id);
      this.message = '行动已确认，可在手机和平板继续处理';
      await this.refreshActions();
    } catch (_) {
      this.message = '仍有未解决问题，暂不能确认';
    } finally {
      this.loading = false;
    }
  }

  private async complete(): Promise<void> {
    this.loading = true;
    try {
      this.action = await this.api.complete(this.action.id);
      this.message = '行动已完成，状态已同步';
      await this.refreshActions();
    } catch (_) {
      this.message = '只有已确认的行动才能完成';
    } finally {
      this.loading = false;
    }
  }

  private async dismiss(): Promise<void> {
    this.loading = true;
    try {
      this.action = await this.api.dismiss(this.action.id);
      this.message = '行动已忽略，可在历史记录中追溯';
      await this.refreshActions();
    } catch (_) {
      this.message = '当前行动无法忽略';
    } finally {
      this.loading = false;
    }
  }

  @Builder
  SectionTitle(title: string, subtitle: string) {
    Column({ space: 4 }) {
      Text(title).fontSize(24).fontWeight(FontWeight.Bold).fontColor('#102C36')
      Text(subtitle).fontSize(14).fontColor('#668087')
    }.alignItems(HorizontalAlign.Start).width('100%')
  }

  @Builder
  EvidenceRow(item: EvidenceItem) {
    Column({ space: 4 }) {
      Row() {
        Text(item.field_name).fontSize(12).fontColor('#075E56')
          .padding({ left: 8, right: 8, top: 4, bottom: 4 })
          .backgroundColor('#D9F5EC').borderRadius(12)
        Blank()
        Text(item.source).fontSize(11).fontColor('#789095')
      }.width('100%')
      Text(`“${item.quote}”`).fontSize(13).fontColor('#31545B').width('100%')
    }.padding(10).width('100%').backgroundColor('#F3F8F7').borderRadius(12)
  }

  @Builder
  ActionCard() {
    Column({ space: 14 }) {
      Row() {
        Column({ space: 4 }) {
          Text(this.action.title).fontSize(21).fontWeight(FontWeight.Bold).fontColor('#102C36')
          Text(this.action.source).fontSize(13).fontColor('#6C858B')
        }.alignItems(HorizontalAlign.Start).layoutWeight(1)
        Column({ space: 5 }) {
          Text(statusLabel(this.action.status)).fontSize(12).fontColor('#075E56')
          Text(`${Math.round(this.action.confidence * 100)}%`).fontSize(13)
            .fontWeight(FontWeight.Medium).fontColor('#075E56')
        }.padding({ left: 11, right: 11, top: 7, bottom: 7 })
          .backgroundColor('#D9F5EC').borderRadius(16)
      }.width('100%')

      Row({ space: 10 }) {
        Text('截止').fontSize(13).fontColor('#678087')
        Text(this.formatDate(this.action.due_at)).fontSize(16)
          .fontWeight(FontWeight.Medium).fontColor('#173A44')
      }.width('100%')

      if (this.action.location) {
        Row({ space: 10 }) {
          Text('地点').fontSize(13).fontColor('#678087')
          Text(this.action.location).fontSize(15).fontColor('#173A44')
        }.width('100%')
      }

      if (this.action.materials.length > 0) {
        Flex({ wrap: FlexWrap.Wrap }) {
          ForEach(this.action.materials, (item: string) => {
            Text(item).fontSize(13).fontColor('#31545B')
              .padding({ left: 10, right: 10, top: 6, bottom: 6 })
              .margin({ right: 8, bottom: 8 }).backgroundColor('#EEF5F4').borderRadius(14)
          })
        }.width('100%')
      }

      ForEach(this.action.warnings, (warning: string) => {
        Text(warning).fontSize(13).fontColor('#7A4B00')
          .padding(11).width('100%').backgroundColor('#FFF1CE').borderRadius(12)
      })

      if (this.action.clarification_questions.length > 0) {
        Column({ space: 9 }) {
          Text(this.action.clarification_questions[0]).fontSize(14)
            .fontWeight(FontWeight.Medium).fontColor('#7A3300').width('100%')
          TextInput({ text: this.clarificationDue, placeholder: '例如 2026-07-26T18:00:00' })
            .onChange((value: string) => this.clarificationDue = value)
            .height(44).backgroundColor(Color.White).borderRadius(12)
          Button('提交澄清').height(42).width('100%').fontColor('#073C3A')
            .backgroundColor('#FFD98A').borderRadius(13)
            .onClick(() => this.clarify())
        }.padding(12).width('100%').backgroundColor('#FFF8E7').borderRadius(14)
      }

      Row() {
        Text('字段证据').fontSize(15).fontWeight(FontWeight.Medium).fontColor('#234A52')
        Blank()
        Text(this.showEvidence ? '收起' : '展开').fontSize(13).fontColor('#075E56')
      }.width('100%').onClick(() => this.showEvidence = !this.showEvidence)

      if (this.showEvidence) {
        ForEach(this.action.evidence, (item: EvidenceItem) => {
          this.EvidenceRow(item)
        })
      }

      Row({ space: 10 }) {
        if (this.action.status === 'pending_confirmation') {
          Button('确认行动').layoutWeight(1).height(44).fontColor(Color.White)
            .backgroundColor('#0D535B').borderRadius(14)
            .onClick(() => this.confirm())
        }
        if (this.action.status === 'confirmed') {
          Button('标记完成').layoutWeight(1).height(44).fontColor(Color.White)
            .backgroundColor('#0D535B').borderRadius(14)
            .onClick(() => this.complete())
        }
        if (this.action.status !== 'completed' && this.action.status !== 'dismissed') {
          Button('忽略').layoutWeight(1).height(44).fontColor('#34545B')
            .backgroundColor('#E7F0EF').borderRadius(14)
            .onClick(() => this.dismiss())
        }
      }.width('100%')
    }
    .padding(18).width('100%').backgroundColor(Color.White).borderRadius(22)
    .shadow({ radius: 20, color: '#160A2C36', offsetY: 8 })
  }

  @Builder
  ActionTimeline() {
    Column({ space: 10 }) {
      this.SectionTitle('行动驾驶舱', '平板查看全局状态，手机聚焦当前一步')
      ForEach(this.actions.slice(0, 6), (item: ActionItem) => {
        Row({ space: 10 }) {
          Column({ space: 3 }) {
            Text(item.title).fontSize(15).fontWeight(FontWeight.Medium)
              .fontColor('#173A44').maxLines(1)
            Text(this.formatDate(item.due_at)).fontSize(12).fontColor('#789095')
          }.alignItems(HorizontalAlign.Start).layoutWeight(1)
          Text(statusLabel(item.status)).fontSize(11).fontColor('#075E56')
            .padding({ left: 8, right: 8, top: 5, bottom: 5 })
            .backgroundColor('#D9F5EC').borderRadius(12)
        }.padding(12).width('100%').backgroundColor(Color.White).borderRadius(14)
          .onClick(() => this.action = item)
      })
    }.width('100%')
  }

  build() {
    Scroll() {
      Column({ space: 18 }) {
        Row() {
          Column({ space: 2 }) {
            Text('CampusFlow').fontSize(30).fontWeight(FontWeight.Bold).fontColor('#F4FFFF')
            Text('校园事务证据链智能体').fontSize(15).fontColor('#C8E3E1')
          }.alignItems(HorizontalAlign.Start)
          Blank()
          Text('手机 × 平板').fontSize(13).fontColor('#073C3A')
            .padding({ left: 12, right: 12, top: 8, bottom: 8 })
            .backgroundColor('#74E1C4').borderRadius(18)
        }.padding(20).width('100%').backgroundColor('#0D535B').borderRadius(24)

        GridRow({ columns: { sm: 4, md: 8, lg: 12 }, gutter: 16 }) {
          GridCol({ span: { sm: 4, md: 4, lg: 5 } }) {
            Column({ space: 14 }) {
              this.SectionTitle('随手采集', '粘贴通知；后续可接分享、拍照和语音')
              TextArea({ text: this.inputText, placeholder: '粘贴一条校园通知…' })
                .onChange((value: string) => this.inputText = value)
                .height(150).padding(14).fontSize(15)
                .backgroundColor(Color.White).borderRadius(17)
              Button(this.loading ? '处理中…' : '生成带证据的行动卡')
                .enabled(!this.loading).width('100%').height(50).fontSize(16)
                .fontWeight(FontWeight.Medium).fontColor('#073C3A')
                .backgroundColor('#74E1C4').borderRadius(17)
                .onClick(() => this.capture())
              Text(this.message).fontSize(13).fontColor('#6B8288').width('100%')
              this.ActionTimeline()
            }.width('100%')
          }
          GridCol({ span: { sm: 4, md: 4, lg: 7 } }) {
            Column({ space: 14 }) {
              this.SectionTitle('可信行动卡', '有据、可问、可控、可回退')
              this.ActionCard()
            }.width('100%')
          }
        }.width('100%')
      }
      .padding({ left: 20, right: 20, top: 18, bottom: 32 })
      .width('100%').backgroundColor('#F3F8F7')
    }.width('100%').height('100%')
  }
}
