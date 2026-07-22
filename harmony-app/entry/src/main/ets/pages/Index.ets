import { ActionItem, demoAction } from '../models/ActionModels';
import { CampusFlowApi } from '../services/CampusFlowApi';

@Entry
@Component
struct Index {
  @State private inputText: string = '竞赛初赛提交\n截止：2026年7月26日 24:00\n材料：创意描述、设计稿、作品介绍文档';
  @State private action: ActionItem = demoAction;
  @State private loading: boolean = false;
  @State private message: string = '当前为可离线演示的 Mock 行动卡';
  private api: CampusFlowApi = new CampusFlowApi();

  @Builder
  SectionTitle(title: string, subtitle: string) {
    Column({ space: 4 }) {
      Text(title).fontSize(26).fontWeight(FontWeight.Bold).fontColor('#102C36')
      Text(subtitle).fontSize(14).fontColor('#668087')
    }.alignItems(HorizontalAlign.Start).width('100%')
  }

  @Builder
  ActionCard() {
    Column({ space: 14 }) {
      Row() {
        Column({ space: 4 }) {
          Text(this.action.title).fontSize(22).fontWeight(FontWeight.Bold).fontColor('#102C36')
          Text(this.action.source).fontSize(13).fontColor('#6C858B')
        }.alignItems(HorizontalAlign.Start).layoutWeight(1)
        Text(`${Math.round(this.action.confidence * 100)}%`)
          .fontSize(14).fontWeight(FontWeight.Medium).fontColor('#075E56')
          .padding({ left: 12, right: 12, top: 7, bottom: 7 })
          .backgroundColor('#D9F5EC').borderRadius(18)
      }.width('100%')

      if (this.action.due_at) {
        Row({ space: 10 }) {
          Text('截止').fontSize(13).fontColor('#678087')
          Text(this.action.due_at).fontSize(16).fontWeight(FontWeight.Medium).fontColor('#173A44')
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

      if (this.action.warnings.length > 0) {
        Text(this.action.warnings[0]).fontSize(14).fontColor('#7A4B00')
          .padding(12).width('100%').backgroundColor('#FFF1CE').borderRadius(12)
      }

      Divider().color('#DFEAE8')
      Row() {
        Text('原始证据').fontSize(15).fontWeight(FontWeight.Medium).fontColor('#234A52')
        Blank()
        Text(this.action.evidence.length > 0 ? this.action.evidence[0].quote : '等待识别')
          .fontSize(13).fontColor('#5E787E').maxLines(1).textOverflow({ overflow: TextOverflow.Ellipsis })
      }.width('100%')
    }
    .padding(20).width('100%').backgroundColor(Color.White).borderRadius(24)
    .shadow({ radius: 24, color: '#160A2C36', offsetY: 10 })
  }

  build() {
    Scroll() {
      Column({ space: 20 }) {
        Row() {
          Column({ space: 2 }) {
            Text('CampusFlow').fontSize(30).fontWeight(FontWeight.Bold).fontColor('#F4FFFF')
            Text('把碎片通知变成可信行动').fontSize(15).fontColor('#C8E3E1')
          }.alignItems(HorizontalAlign.Start)
          Blank()
          Text('手机 × 平板').fontSize(13).fontColor('#073C3A')
            .padding({ left: 12, right: 12, top: 8, bottom: 8 })
            .backgroundColor('#74E1C4').borderRadius(18)
        }.padding(22).width('100%').backgroundColor('#0D535B').borderRadius(26)

        this.SectionTitle('随手采集', '粘贴通知；后续接入分享、拍照和语音')
        TextArea({ text: this.inputText, placeholder: '粘贴一条校园通知…' })
          .onChange((value: string) => this.inputText = value)
          .height(150).padding(16).fontSize(15).backgroundColor(Color.White).borderRadius(18)

        Button(this.loading ? '正在识别…' : '生成带证据的行动卡')
          .enabled(!this.loading)
          .width('100%').height(52).fontSize(16).fontWeight(FontWeight.Medium)
          .fontColor('#073C3A').backgroundColor('#74E1C4').borderRadius(18)
          .onClick(async () => {
            this.loading = true;
            try {
              this.action = await this.api.capture(this.inputText);
              this.message = 'Agent 服务已返回结构化结果';
            } catch (_) {
              this.action = demoAction;
              this.message = '服务暂不可用，已切换到安全 Mock 演示';
            } finally {
              this.loading = false;
            }
          })

        Text(this.message).fontSize(13).fontColor('#6B8288').width('100%')
        this.SectionTitle('待确认行动', '不确定时先追问，不擅自写入日程')
        this.ActionCard()

        Row({ space: 12 }) {
          Button('需要修改').layoutWeight(1).height(48).fontColor('#34545B')
            .backgroundColor('#E7F0EF').borderRadius(16)
          Button('确认行动').layoutWeight(1).height(48).fontColor(Color.White)
            .backgroundColor('#0D535B').borderRadius(16)
        }.width('100%')
      }
      .padding({ left: 22, right: 22, top: 20, bottom: 36 })
      .width('100%').minHeight('100%').backgroundColor('#F3F8F7')
    }.width('100%').height('100%')
  }
}

