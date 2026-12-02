# فلو درخواست محصول تا ریلیز

این فلو از همان مدلی ساخته شده که [فایل BPMN](request-to-release.bpmn) را می‌سازد. برای ویرایش، `model.py` را تغییر دهید و `python3 model.py && python3 gen_flow.py` را اجرا کنید.

- [تصویر کامل BPMN](request-to-release.png) · [نسخه SVG](request-to-release.svg)
- فایل `.bpmn` در [bpmn.io](https://demo.bpmn.io) یا Camunda Modeler باز می‌شود. لینک مستند هر گام در بخش Documentation همان گام ثبت شده است.

## ساختار Dual Track

تیم محصول و توسعه با ساختار **Dual Track** کار می‌کنند ([راهنمای ساختار و شیوه همکاری توسعه محصول](https://doc.greenweb.ir/spaces/pro/pages/361038544/%D8%B3%D8%A7%D8%AE%D8%AA%D8%A7%D8%B1+%D9%88+%D8%B4%DB%8C%D9%88%D9%87+%D9%87%D9%85%DA%A9%D8%A7%D8%B1%DB%8C+%D8%AA%D9%88%D8%B3%D8%B9%D9%87+%D9%85%D8%AD%D8%B5%D9%88%D9%84)):

| Track | مالک | از کجا تا کجا | خروجی |
|---|---|---|---|
| **Discovery** | تیم محصول | از ورود درخواست (Pro-Dev، Discovery، بتل) تا **Ready for Development** | مسئله اعتبارسنجی‌شده، اولویت، PRD، طرح Figma و تأیید CPO |
| **Delivery** | تیم توسعه | از **ورود به بورد تیم توسعه** (Refinement، Planning، اسپرینت، QA، استقرار) تا **Release Note**؛ به‌علاوه کارهای Unplanned از Pro-Task | قابلیت منتشرشده روی Production و اعلام‌شده در Release Notes |

- **مرز دو Track:** کارت Ready for Development و ورود به جلسه Refinement. هر گام قبل از ورود به بورد توسعه Discovery است.
- **Pro-Task:** کار Unplanned است: نیاز لحظه‌ای ذی‌نفع یا مشکل مشتری که باید همان لحظه حل شود. مستقیم وارد بورد تیم Delivery مربوط می‌شود و تیم Discovery فقط در جریان قرار می‌گیرد، بدون تمرکز روی پیشبردش.
- **بعد از Release Note:** سنجش اثر با معیار BRD/PRD و KR دوباره کار محصول است و نتیجه‌اش ورودی Discovery بعدی می‌شود.
- دو Track موازی جلو می‌روند: وقتی تیم توسعه اپیک‌های این فصل را Deliver می‌کند، محصول اپیک‌های فصل بعد را Discover می‌کند.

## قواعد این نسخه

- **اولویت‌بندی:** محصول با RICE و Kano اولویت می‌دهد ([شیت اولویت‌بندی](https://docs.google.com/spreadsheets/d/16SqbvyrkIKHTOpUNkk4y7AXzwf38-tkoV9zW1NnVR0U/edit?gid=1747717596#gid=1747717596)). ترتیب نهایی ممکن است با تجربه مدیر محصول یا فشار ذی‌نفع ارشد تغییر کند.
- **SLA:** هر جا منابع چند عدد گفته‌اند، کمترین مقدار آمده است: در انتظار بررسی ۲ روز، شفاف‌سازی ۱۰ روز، پاسخ اولیه Triage ۷ روز کاری، آماده‌سازی PRD حداقل ۴ روز، تأیید PRD ۲ روز.
- **Pro-Task:** مسیر Unplanned، مستقیم به Delivery؛ بخش Dual Track را ببینید.
- **پس از ریلیز:** بعد از تست موفق Production، سه کار موازی انجام می‌شود: انتشار [Release Note در Confluence](https://doc.greenweb.ir/spaces/pro/pages/201920591/Release+Notes)، دمو برای ذی‌نفعان در Sprint Review، و مستندسازی و آموزش. بعد اثر با معیار BRD/PRD و KR سنجیده می‌شود.

## فلوچارت

```mermaid
flowchart TD
  subgraph DISC["DISCOVERY TRACK — مسئولیت محصول"]
    subgraph P1["۱. ورودی‌ها"]
      S_Quarter(["شروع فصل"])
      T_Strategy["استراتژی محصول و مأموریت بتل"]
      T_OKR["تعیین OKR فصل"]
      S_Insight(["بینش Discovery، مشتری، NPS و رقبا"])
      S_DevNeed(["نیاز توسعه"])
      T_ProDev["ثبت Product Request در Pro-Dev + پیوست BRD"]
      S_TaskNeed(["کار کوچک / پشتیبانی"])
      T_ProTask["ثبت تسک در Pro-Task"]
    end
    subgraph P2["۲. بررسی و Triage در Pro-Dev"]
      T_Review["در انتظار بررسی: کنترل محصول، Assignee و Component — SLA ۲ روز"]
      T_Clarify["شفاف‌سازی با ثبت‌کننده — SLA ۱۰ روز"]
      T_Triage["Triage و اولویت‌بندی با RICE، Kano، بتل و OKR — SLA ۷ روز کاری"]
      G_Decision{"تصمیم Triage"}
      T_Split["تقسیم درخواست"]
      T_Reject["لغو و ثبت دلیل در کامنت"]
      E_Rejected(["رد شد"])
      T_Future["انتقال به «توسعه در آینده»"]
      E_Future(["در صف آینده"])
    end
    subgraph P3["۳. رودمپ تا Ready for Development"]
      T_Backlog["Product Backlog رودمپ: ثبت اپیک و اولویت"]
      T_Problem["Problem Discovery: اعتبارسنجی، KPI، بخش مسئله PRD"]
      G_Value{"ارزش توسعه دارد؟"}
      T_Discard["Needs More Data / Discarded"]
      E_Discarded(["بایگانی"])
      T_Concept["Concept & Ideation: راهکار و وایرفریم"]
      T_UX["UX & Specification: Figma و تکمیل PRD — حداقل ۴ روز"]
      T_StakeApprove["تأیید PRD توسط ذی‌نفع — SLA ۲ روز"]
      T_CPO["CPO Review & Approval"]
      G_CPO{"تأیید CPO؟"}
      T_Ready["Ready for Development: INVEST، وابستگی، متریک"]
    end
  end
  subgraph DELV["DELIVERY TRACK — مسئولیت تیم توسعه"]
    subgraph P4["۴. Pro-Task: کار Unplanned"]
      T_Unplanned["کار Unplanned: ورود مستقیم به بورد تیم Delivery مربوط"]
    end
    subgraph P5["۵. بورد توسعه: Refinement تا Production"]
      T_Refine["Refinement: شکستن اپیک به Story، معیار پذیرش، برآورد"]
      T_Planning["Sprint Planning: ورود به Sprint Backlog و تعیین مالک"]
      T_Develop["Dev in Progress"]
      T_CodeReview["Code Review"]
      T_PDReview["Product / Design Review"]
      T_QA["Ready for QA / QA in Progress — TestFLO"]
      G_Bug{"باگ دارد؟"}
      T_Fix["Waiting For Fix: رفع باگ"]
      T_ReadyRel["Ready To Release On Production"]
      T_Deploy["استقرار روی Production با GitLab CI و ArgoCD"]
      T_ProdTest["Production Test in Progress"]
      G_ProdIssue{"مشکل در Production؟"}
      T_ProdFix["We Have Issue on Production: رفع"]
    end
    subgraph P6["۶. Release Note، دمو و مستندسازی"]
      G_Split{"موازی"}
      T_ReleaseNote["انتشار Release Note در Confluence"]
      T_Demo["دمو برای ذی‌نفعان در Sprint Review"]
      T_Docs["مستندسازی، اطلاع‌رسانی و آموزش"]
      G_Join{"موازی"}
    end
  end
  subgraph LEARN["DISCOVERY — سنجش اثر و یادگیری"]
    subgraph P7["۷. سنجش اثر و OKR"]
      T_Measure["سنجش اثر با معیار BRD/PRD و KR؛ بستن درخواست"]
      E_Done(["Done"])
    end
  end
  S_Quarter --> T_Strategy
  T_Strategy --> T_OKR
  T_OKR -->|اپیک‌های فصل| T_Backlog
  S_Insight --> T_Backlog
  S_DevNeed --> T_ProDev
  T_ProDev --> T_Review
  S_TaskNeed --> T_ProTask
  T_ProTask -->|Unplanned| T_Unplanned
  T_Unplanned --> T_Develop
  T_Review --> T_Clarify
  T_Clarify --> T_Triage
  T_Triage --> G_Decision
  G_Decision -->|پذیرش| T_Backlog
  G_Decision -->|نیاز به شفاف‌سازی| T_Clarify
  G_Decision -->|تقسیم| T_Split
  T_Split --> T_Triage
  G_Decision -->|رد| T_Reject
  T_Reject --> E_Rejected
  G_Decision -->|آینده| T_Future
  T_Future --> E_Future
  T_Backlog --> T_Problem
  T_Problem --> G_Value
  G_Value -->|بله| T_Concept
  G_Value -->|خیر| T_Discard
  T_Discard --> E_Discarded
  T_Concept --> T_UX
  T_UX --> T_StakeApprove
  T_StakeApprove --> T_CPO
  T_CPO --> G_CPO
  G_CPO -->|بله| T_Ready
  G_CPO -->|خیر| T_Concept
  T_Ready --> T_Refine
  T_Refine --> T_Planning
  T_Planning --> T_Develop
  T_Develop --> T_CodeReview
  T_CodeReview --> T_PDReview
  T_PDReview --> T_QA
  T_QA --> G_Bug
  G_Bug -->|بله| T_Fix
  T_Fix --> T_QA
  G_Bug -->|خیر| T_ReadyRel
  T_ReadyRel --> T_Deploy
  T_Deploy --> T_ProdTest
  T_ProdTest --> G_ProdIssue
  G_ProdIssue -->|بله| T_ProdFix
  T_ProdFix --> T_Deploy
  G_ProdIssue -->|خیر| G_Split
  G_Split --> T_ReleaseNote
  G_Split --> T_Demo
  G_Split --> T_Docs
  T_ReleaseNote --> G_Join
  T_Demo --> G_Join
  T_Docs --> G_Join
  G_Join --> T_Measure
  T_Measure --> E_Done
  click T_Strategy href "https://docs.google.com/document/d/1HBMb3POmQnpb2oRwlSAHup-SbKQlu1lsu-ELrtejWNk/edit?usp=sharing" _blank
  click T_OKR href "https://jira.greenweb.ir/plugins/servlet/oboard/main/workspaces/4/objectives/alignment/table?intervalIds=%5B105%5D&assigneeIds=%5B0%5D&groupIds=%5B22%5D&gradeTypes=%5B0%5D&OKRTypeIds=%5B0%5D&dueDates=null&startDates=null&lastGradeUpdateDates=null&lastComment=%5B0%2Cnull%5D&labelIds=%5B0%5D&stakeholderIds=%5B0%5D&sortOrder=%5B%5D&sortChildren=false&cff=%5B%5D&expandedItems=%5B%224699-0%22%2C%224700-0%22%2C%224701-0%22%5D" _blank
  click S_Insight href "https://doc.greenweb.ir/spaces/pro/pages/223150743/Customer+Insights" _blank
  click T_ProDev href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=160" _blank
  click T_ProTask href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=161" _blank
  click T_Review href "https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900" _blank
  click T_Clarify href "https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900" _blank
  click T_Triage href "https://docs.google.com/spreadsheets/d/16SqbvyrkIKHTOpUNkk4y7AXzwf38-tkoV9zW1NnVR0U/edit?gid=1747717596#gid=1747717596" _blank
  click T_Split href "https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900" _blank
  click T_Reject href "https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900" _blank
  click T_Future href "https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900" _blank
  click T_Backlog href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=393" _blank
  click T_Problem href "https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864" _blank
  click T_Discard href "https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864" _blank
  click T_Concept href "https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864" _blank
  click T_UX href "https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864" _blank
  click T_StakeApprove href "https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900" _blank
  click T_CPO href "https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864" _blank
  click T_Ready href "https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864" _blank
  click T_Refine href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_Unplanned href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=161" _blank
  click T_Planning href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_Develop href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_CodeReview href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_PDReview href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_QA href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_Fix href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_ReadyRel href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_Deploy href "https://doc.greenweb.ir/spaces/pro/pages/331417838/Processes+Guidelines" _blank
  click T_ProdTest href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_ProdFix href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_ReleaseNote href "https://doc.greenweb.ir/spaces/pro/pages/201920591/Release+Notes" _blank
  click T_Demo href "https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355" _blank
  click T_Docs href "https://doc.greenweb.ir/spaces/pro/pages/331417838/Processes+Guidelines" _blank
  click T_Measure href "https://doc.greenweb.ir/spaces/pro/pages/278661331/Performance+Reports" _blank
  classDef ev fill:#eef6ff,stroke:#1e5aa8;
  classDef gw fill:#fff7e0,stroke:#b07a00;
  classDef rel fill:#e8f7ee,stroke:#1f7a45;
  class S_Quarter,S_Insight,S_DevNeed,S_TaskNeed,E_Rejected,E_Future,E_Discarded,E_Done ev;
  class G_Decision,G_Value,G_CPO,G_Bug,G_ProdIssue,G_Split,G_Join gw;
  class T_ReleaseNote,T_Demo,T_Docs,T_Measure rel;
  style DISC fill:#eef4fb,stroke:#1e5aa8,stroke-width:2px;
  style LEARN fill:#eef4fb,stroke:#1e5aa8,stroke-width:2px;
  style DELV fill:#fbeef0,stroke:#b23a48,stroke-width:2px;
```

## گام‌ها و لینک مستندات

### ۱. ورودی‌ها — Discovery (محصول)

| گام | نقش | SLA | مستند |
|---|---|---|---|
| استراتژی محصول و مأموریت بتل | استراتژی، بتل، OKR و Discovery | — | [سند Product Discovery](https://docs.google.com/document/d/1HBMb3POmQnpb2oRwlSAHup-SbKQlu1lsu-ELrtejWNk/edit?usp=sharing) · [شیت استراتژی سرور](https://docs.google.com/spreadsheets/d/16SqbvyrkIKHTOpUNkk4y7AXzwf38-tkoV9zW1NnVR0U/edit?usp=sharing) |
| تعیین OKR فصل | استراتژی، بتل، OKR و Discovery | — | [بورد OKR](https://jira.greenweb.ir/plugins/servlet/oboard/main/workspaces/4/objectives/alignment/table?intervalIds=%5B105%5D&assigneeIds=%5B0%5D&groupIds=%5B22%5D&gradeTypes=%5B0%5D&OKRTypeIds=%5B0%5D&dueDates=null&startDates=null&lastGradeUpdateDates=null&lastComment=%5B0%2Cnull%5D&labelIds=%5B0%5D&stakeholderIds=%5B0%5D&sortOrder=%5B%5D&sortChildren=false&cff=%5B%5D&expandedItems=%5B%224699-0%22%2C%224700-0%22%2C%224701-0%22%5D) |
| بینش Discovery، مشتری، NPS و رقبا | استراتژی، بتل، OKR و Discovery | — | [Customer Insights و NPS](https://doc.greenweb.ir/spaces/pro/pages/223150743/Customer+Insights) · [سند Product Discovery](https://docs.google.com/document/d/1HBMb3POmQnpb2oRwlSAHup-SbKQlu1lsu-ELrtejWNk/edit?usp=sharing) |
| ثبت Product Request در Pro-Dev + پیوست BRD | ذی‌نفع / درخواست‌دهنده | — | [بورد Pro-Dev](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=160) · [BRDهای ۱۴۰۵](https://doc.greenweb.ir/spaces/pro/pages/343146536/BRD-1405) · [دستورالعمل BRD و PRD](https://doc.greenweb.ir/spaces/pro/pages/269944673/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%A7%DB%8C%D8%AC%D8%A7%D8%AF+%D9%88+%D9%85%D8%AF%DB%8C%D8%B1%DB%8C%D8%AA+%D8%A7%D8%B3%D9%86%D8%A7%D8%AF+PRD+%D9%88+BRD) · [تحلیل فرایند BRD](https://doc.greenweb.ir/pages/viewpage.action?pageId=278661365) |
| ثبت تسک در Pro-Task | ذی‌نفع / درخواست‌دهنده | — | [بورد Pro-Task](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=161) |

### ۲. بررسی و Triage در Pro-Dev — Discovery (محصول)

| گام | نقش | SLA | مستند |
|---|---|---|---|
| در انتظار بررسی: کنترل محصول، Assignee و Component — SLA ۲ روز | مدیر محصول | حداکثر ۲ روز | [راهنمای Pro-Dev](https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900) |
| شفاف‌سازی با ثبت‌کننده — SLA ۱۰ روز | مدیر محصول | حداکثر ۱۰ روز | [راهنمای Pro-Dev](https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900) · [BRDهای ۱۴۰۵](https://doc.greenweb.ir/spaces/pro/pages/343146536/BRD-1405) · [دستورالعمل BRD و PRD](https://doc.greenweb.ir/spaces/pro/pages/269944673/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%A7%DB%8C%D8%AC%D8%A7%D8%AF+%D9%88+%D9%85%D8%AF%DB%8C%D8%B1%DB%8C%D8%AA+%D8%A7%D8%B3%D9%86%D8%A7%D8%AF+PRD+%D9%88+BRD) |
| Triage و اولویت‌بندی با RICE، Kano، بتل و OKR — SLA ۷ روز کاری | مدیر محصول | پاسخ اولیه حداکثر ۷ روز کاری | [شیت اولویت‌بندی RICE و Kano](https://docs.google.com/spreadsheets/d/16SqbvyrkIKHTOpUNkk4y7AXzwf38-tkoV9zW1NnVR0U/edit?gid=1747717596#gid=1747717596) · [سند Product Discovery](https://docs.google.com/document/d/1HBMb3POmQnpb2oRwlSAHup-SbKQlu1lsu-ELrtejWNk/edit?usp=sharing) |
| تصمیم Triage | مدیر محصول | — | — |
| تقسیم درخواست | مدیر محصول | — | [راهنمای Pro-Dev](https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900) |
| لغو و ثبت دلیل در کامنت | مدیر محصول | — | [راهنمای Pro-Dev](https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900) |
| انتقال به «توسعه در آینده» | مدیر محصول | — | [راهنمای Pro-Dev](https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900) |

### ۳. رودمپ تا Ready for Development — Discovery (محصول)

| گام | نقش | SLA | مستند |
|---|---|---|---|
| Product Backlog رودمپ: ثبت اپیک و اولویت | مدیر محصول | — | [رودمپ Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=393) · [راهنمای رودمپ](https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864) · [شیت اولویت‌بندی RICE و Kano](https://docs.google.com/spreadsheets/d/16SqbvyrkIKHTOpUNkk4y7AXzwf38-tkoV9zW1NnVR0U/edit?gid=1747717596#gid=1747717596) |
| Problem Discovery: اعتبارسنجی، KPI، بخش مسئله PRD | مدیر محصول | حداقل ۴ روز (۴ تا ۶ روز بسته به حجم) | [راهنمای رودمپ](https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864) · [دستورالعمل BRD و PRD](https://doc.greenweb.ir/spaces/pro/pages/269944673/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%A7%DB%8C%D8%AC%D8%A7%D8%AF+%D9%88+%D9%85%D8%AF%DB%8C%D8%B1%DB%8C%D8%AA+%D8%A7%D8%B3%D9%86%D8%A7%D8%AF+PRD+%D9%88+BRD) · [سند Product Discovery](https://docs.google.com/document/d/1HBMb3POmQnpb2oRwlSAHup-SbKQlu1lsu-ELrtejWNk/edit?usp=sharing) |
| ارزش توسعه دارد؟ | مدیر محصول | — | — |
| Needs More Data / Discarded | مدیر محصول | — | [راهنمای رودمپ](https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864) |
| Concept & Ideation: راهکار و وایرفریم | مدیر محصول | — | [راهنمای رودمپ](https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864) |
| UX & Specification: Figma و تکمیل PRD — حداقل ۴ روز | مدیر محصول | — | [راهنمای رودمپ](https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864) · [دستورالعمل BRD و PRD](https://doc.greenweb.ir/spaces/pro/pages/269944673/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%A7%DB%8C%D8%AC%D8%A7%D8%AF+%D9%88+%D9%85%D8%AF%DB%8C%D8%B1%DB%8C%D8%AA+%D8%A7%D8%B3%D9%86%D8%A7%D8%AF+PRD+%D9%88+BRD) · [ساختار همکاری و Dual Track](https://doc.greenweb.ir/spaces/pro/pages/361038544/%D8%B3%D8%A7%D8%AE%D8%AA%D8%A7%D8%B1+%D9%88+%D8%B4%DB%8C%D9%88%D9%87+%D9%87%D9%85%DA%A9%D8%A7%D8%B1%DB%8C+%D8%AA%D9%88%D8%B3%D8%B9%D9%87+%D9%85%D8%AD%D8%B5%D9%88%D9%84) |
| تأیید PRD توسط ذی‌نفع — SLA ۲ روز | ذی‌نفع / درخواست‌دهنده | حداکثر ۲ روز | [راهنمای Pro-Dev](https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900) · [دستورالعمل BRD و PRD](https://doc.greenweb.ir/spaces/pro/pages/269944673/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%A7%DB%8C%D8%AC%D8%A7%D8%AF+%D9%88+%D9%85%D8%AF%DB%8C%D8%B1%DB%8C%D8%AA+%D8%A7%D8%B3%D9%86%D8%A7%D8%AF+PRD+%D9%88+BRD) |
| CPO Review & Approval | CPO | — | [راهنمای رودمپ](https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864) |
| تأیید CPO؟ | CPO | — | — |
| Ready for Development: INVEST، وابستگی، متریک | مدیر محصول | — | [راهنمای رودمپ](https://doc.greenweb.ir/pages/viewpage.action?pageId=361040864) |

### ۴. Pro-Task: کار Unplanned — Delivery (تیم توسعه)

| گام | نقش | SLA | مستند |
|---|---|---|---|
| کار Unplanned: ورود مستقیم به بورد تیم Delivery مربوط | تیم توسعه (Dev، Design، Tech Lead) | — | [بورد Pro-Task](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=161) · [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |

### ۵. بورد توسعه: Refinement تا Production — Delivery (تیم توسعه)

| گام | نقش | SLA | مستند |
|---|---|---|---|
| Refinement: شکستن اپیک به Story، معیار پذیرش، برآورد | تیم توسعه (Dev، Design، Tech Lead) | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) · [ساختار همکاری و Dual Track](https://doc.greenweb.ir/spaces/pro/pages/361038544/%D8%B3%D8%A7%D8%AE%D8%AA%D8%A7%D8%B1+%D9%88+%D8%B4%DB%8C%D9%88%D9%87+%D9%87%D9%85%DA%A9%D8%A7%D8%B1%DB%8C+%D8%AA%D9%88%D8%B3%D8%B9%D9%87+%D9%85%D8%AD%D8%B5%D9%88%D9%84) |
| Sprint Planning: ورود به Sprint Backlog و تعیین مالک | تیم توسعه (Dev، Design، Tech Lead) | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |
| Dev in Progress | تیم توسعه (Dev، Design، Tech Lead) | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |
| Code Review | تیم توسعه (Dev، Design، Tech Lead) | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) · [Processes & Guidelines](https://doc.greenweb.ir/spaces/pro/pages/331417838/Processes+Guidelines) |
| Product / Design Review | مدیر محصول | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |
| Ready for QA / QA in Progress — TestFLO | QA | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) · [Processes & Guidelines](https://doc.greenweb.ir/spaces/pro/pages/331417838/Processes+Guidelines) |
| باگ دارد؟ | QA | — | — |
| Waiting For Fix: رفع باگ | تیم توسعه (Dev، Design، Tech Lead) | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |
| Ready To Release On Production | DevOps / انتشار | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |
| استقرار روی Production با GitLab CI و ArgoCD | DevOps / انتشار | — | [Processes & Guidelines](https://doc.greenweb.ir/spaces/pro/pages/331417838/Processes+Guidelines) |
| Production Test in Progress | QA | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |
| مشکل در Production؟ | QA | — | — |
| We Have Issue on Production: رفع | تیم توسعه (Dev، Design، Tech Lead) | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |

### ۶. Release Note، دمو و مستندسازی — Delivery (تیم توسعه)

| گام | نقش | SLA | مستند |
|---|---|---|---|
| انتشار Release Note در Confluence | مدیر محصول | — | [Release Notes](https://doc.greenweb.ir/spaces/pro/pages/201920591/Release+Notes) · [دستورالعمل ثبت ریلیز نوت](https://doc.greenweb.ir/spaces/pro/pages/269942895/%D8%AF%D8%B3%D8%AA%D9%88%D8%B1%D8%A7%D9%84%D8%B9%D9%85%D9%84+%D8%AB%D8%A8%D8%AA+%D8%B1%DB%8C%D9%84%DB%8C%D8%B2+%D9%86%D9%88%D8%AA) |
| دمو برای ذی‌نفعان در Sprint Review | مدیر محصول | — | [بورد اسکرام Cloud](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=355) |
| مستندسازی، اطلاع‌رسانی و آموزش | مدیر محصول | — | [Processes & Guidelines](https://doc.greenweb.ir/spaces/pro/pages/331417838/Processes+Guidelines) · [راهنمای Pro-Dev](https://doc.greenweb.ir/pages/viewpage.action?pageId=289046900) |

### ۷. سنجش اثر و OKR — Discovery (محصول)

| گام | نقش | SLA | مستند |
|---|---|---|---|
| سنجش اثر با معیار BRD/PRD و KR؛ بستن درخواست | مدیر محصول | — | [Performance Reports](https://doc.greenweb.ir/spaces/pro/pages/278661331/Performance+Reports) · [بورد OKR](https://jira.greenweb.ir/plugins/servlet/oboard/main/workspaces/4/objectives/alignment/table?intervalIds=%5B105%5D&assigneeIds=%5B0%5D&groupIds=%5B22%5D&gradeTypes=%5B0%5D&OKRTypeIds=%5B0%5D&dueDates=null&startDates=null&lastGradeUpdateDates=null&lastComment=%5B0%2Cnull%5D&labelIds=%5B0%5D&stakeholderIds=%5B0%5D&sortOrder=%5B%5D&sortChildren=false&cff=%5B%5D&expandedItems=%5B%224699-0%22%2C%224700-0%22%2C%224701-0%22%5D) · [بورد Pro-Dev](https://jira.greenweb.ir/secure/RapidBoard.jspa?rapidView=160) |
