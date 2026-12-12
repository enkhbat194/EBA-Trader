# EBA Trader — багийн нэгдсэн ажлын бүртгэл

Эх код: `4c5724d897344a16f5277d469011f89611d55ab3`. Баталгаажсан үндэслэл: [P01 аудит ба мастер төлөвлөгөө](./P01-AUDIT-MN.md), аудитын commit `748a0926528c722e006a773826f20025aca33ab8`.

Хүрээ: зөвхөн статик нотолгоо, ажлын задаргаа, хүлээн авах шалгуур, хараат бус хяналт. Программын код, production, merge/deploy, бодит арилжаа, шинэ backtest, төлбөртэй API ашиглахгүй.

| Ажлын ID | Эзэн | Төлөв | Хүлээн авах шалгуур |
|---|---|---|---|
| COORD-F01-F03-A04 | 04 Backend | ЗАДАРГАА ИРСЭН; A06 хяналтад | Ledger атомар бичилт ба restart/replay; arrival/event freshness; эх мөр, хүлээгдэх үр дүн, тестийн санал тусдаа. |
| COORD-F02-F08-A07 | 07 DevOps | ЗАДАРГАА ИРСЭН; A06 хяналтад | Яг SHA-ийн CI нотолгоо, шалтгаан тодорхойгүй бол UNKNOWN; smoke, rollback/restore ба offline Windows-ийн хүлээн авах шалгуур. |
| COORD-VERIFY-A06 | 06 Risk QA | ДИЗАЙНЫ ХЯНАЛТ ДУУССАН; release/128 VETO | Ажиллуулсан ба санал болгосон тестийг ялгаж, release/real-trading хаалтыг баримтаар шалгах. |
| COORD-INTEGRATE-A01 | 01 Архитектур | НЭГТГЭЛ ИРСЭН; хэрэгжилт/production BLOCKED | Зөрчил, хамаарал, дараагийн багцыг нэгтгэх. |
| COORD-PROVENANCE-A02 / AI-A03 / UI-A05 | 02, 03, 05 | 02/03 баримтын ажил, peer QA дууссан; 05 чат ачаалагдаагүй, Bybe-ийн draft бэлэн | Судалгааны баримт, зөвлөх AI, UI төлөвийг тус тусад нь боловсруулах; судалгааны эрхийг нээхгүй. |

READY, дахин ажигласан хуучин тайлан, илгээх оролдлогыг гүйцэтгэл гэж тооцохгүй. Дараагийн шинэчлэлтэд зөвхөн үнэхээр очсон даалгавар, баталгаажсан хариу, нотолгоо эсвэл шинэ саадыг бүртгэнэ.

## 2026-12-12 — эхний мөчлөг

- 04, 07-д өөр өөр энгийн ChatGPT чатуудаар ID-тай ажлын заавар илгээж, тухайн чатад user message харагдсаныг баталгаажуулсан. Эдгээр нь порцын хүлээн авах шалгууртай статик техникийн задаргаа болохоос кодын ажил биш.
- 04: `6b1c75cc-2c98-83ee-a970-1bcf21814be9` · илгээлтийн ID: d2a043bb-1cfa-4bae-8392-fab3bfc189f8.
- 07: `6b1c75e9-56c0-83ec-a12d-ab544530bfc8` · илгээлтийн ID: 0b49bc1b-510b-44ca-b2ca-d6bd837bbe5b.
- Дараагийн алхам: `COORD-F01-F03-A04-REPORT`, `COORD-F02-F08-A07-REPORT`-ыг эхтэй тулган, A06-д хяналт, A01-д нэгтгэл. Энэ мөрөөр тест, кодын өөрчлөлт, production ажил батлаагүй.

### Эхний хоёр тайлан — ирсэн

- A04 reply ID `f338f70c-73b1-4c0c-af52-a016b18fd793`: нэг transaction ба тогтвортой operation ID, startup reconciliation, additive migration; freshness clocks тусдаа, 1m/5m gap/duplicate, state contract холбох санал. 6 acceptance case **NOT RUN**. `persistence.py` L42–52,92–143; `persistent_momentum.py` L84–99,137–204,267–321; `data_health.py` L29–87; `momentum_engine.py` L121–175,446–504.
- A07 reply ID `a6e0bbef-8782-4805-81db-c3c0dd91453f`: [runtime tests PASS](https://github.com/enkhbat194/EBA-Trader/actions/runs/34007250384), [external smoke FAIL](https://github.com/enkhbat194/EBA-Trader/actions/runs/34007250422), [strict inspect FAIL](https://github.com/enkhbat194/EBA-Trader/actions/runs/34007250459). Түүхэн CI-г одоогийн production гэж тооцохгүй. Exact SHA smoke, offline цэвэр Windows, artifact/schema/ledger rollback-ийн шалгуур санал болгосон. F02 BLOCKED, F08 UNKNOWN.
- A06-д тайлангуудыг хараат бус шалгуулахаар ажил очсон. Илгээлт: 63f864c9-73dc-478b-940e-3fee34f3799e. Нэмэх шалгуур: commit хийгдсэн ч ack өгөхөөс өмнөх тасалдал; ижил ID-д өөр агуулга; хуучин ID-гүй мөрүүдийн migration; stale үед шинэ entry ба monitoring ялгаа. A06-ын дүгнэлт дараах мөрөнд.

### Хараат бус хяналт ба нэгтгэл

- A06 тайлан `c992b955-a400-4d13-b7e3-dda0cdb878d1`: A04/A07-ийн загварыг нөхцөлтэй дэмжив. Commit болсон ч ack очоогүй үе, ижил ID-д өөр агуулга, ID-гүй legacy мөрийн дахин ажиллуулах аюулгүй migration, stale үед шинэ entry-г хориглох ч monitoring үргэлжлэх зэрэг шалгуурыг нэмж баталгаажуулах шаардлагатай. **Шинэ тест 0; release ба 128-ын үнэлгээний VETO хэвээр.** Production, Windows, rollback, хоригийн бодит хэрэгжилт UNKNOWN.
- A01 нэгтгэлийн заавар очсон: chat `6b1c7581-d87c-83e8-9a26-65123945bdba`, илгээлт `a5829609-44d8-45e8-8090-b41e8e7ea2bd`. Дараагийн gate: `COORD-INTEGRATE-A01-REPORT`-ыг шалгаад, 02/03/05-д нэг нэг тодорхой docs-only ажил өгөх. Давхар илгээхгүй.

- A01 тайлан `d8e3d956-79f4-44b3-99e3-1d5b17509535`: 04 (atomic write/freshness) ба 07 (CI/smoke/restore)-ын задаргааг A06-ын шалгууртай нэгтгэсэн. Код/production нь зөвшөөрсөн хүрээнээс гадна, release/128 үнэлгээ BLOCKED. 02/03/05-ын **баримтын** ажлыг draft хэлбэрээр явуулж болно; ажилладаг implementation гэж тооцохгүй.
- 02 илгээлтийн ID: `5aaacfa2-c8bc-45ff-835a-5a84c1221fb1`; 03 илгээлтийн ID: `be0015af-b67e-4fe7-a66d-173eb8baea8c`. 02 тайлан `e118d038-131d-44db-8755-28905cc1e45e` ирсэн, тулгалт хүлээгдэж байна. 03 тайлан `880ba585-c81a-4899-95cd-2bc395c3d64f` ирсэн, тулгалт хүлээгдэж байна.
- 05: зорилтот чатад `Could not load this ChatGPT conversation` гарсан; нэг удаа дахин ачаалсан ч илгээж чадаагүй. Дараагийн хяналтаар зөв чат сэргэсэн тохиолдолд `COORD-UI-A05`-ыг нэг удаа өг; үгүй бол шалтгаан хэвээр гэж тэмдэглэ. 02/03-ын тайланг шалгах ажил тусдаа үргэлжилнэ.


## 2026-12-12 08:56 (+08) — баримтын дараагийн багц

- **02 Quant** (`e118d038-131d-44db-8755-28905cc1e45e`) ба **03 AI** (`880ba585-c81a-4899-95cd-2bc395c3d64f`): шаардлагын тайлан бүрэн ирсэн. **06 peer QA** илгээлт `f7a25def-77b1-43fc-8057-6e60d03b3212`, хариу `5158f37d-ee9c-494a-b39c-dbda9fab672b` (төгсгөлийн маркер баталгаажсан).
- **Quant — баримт дууссан, research BLOCKED:** receipt бүрд эх үүсвэрийн ID, venue/symbol/timeframe, UTC хил, event/arrival/close clock, row count, gap/duplicate, timestamp chronology, lineage ба feature hash. A06 нэмэлт: dataset/build/rules SHA ба workflow/receipt identity-тай гинжилж, өмнөх цонхны identity-г өөрчлөхгүй; hash нь causality нотолгоо биш тул input cutoff ба feature availability тусад нь нотол. [Эхэд тогтоосон нөхцөл](https://github.com/enkhbat194/EBA-Trader/blob/4c5724d897344a16f5277d469011f89611d55ab3/TODO.md#L86-L104): plan/catalog SHA, арван feature SHA, арван workflow ID, бүтэн immutable receipt; 10/10, frozen rules, эзэмшигчийн тусдаа зөвшөөрөл хүртэл 128-ын үнэлгээ хаалттай. **Одоогийн receipt-ийн тоо UNKNOWN.**
- **AI — баримт дууссан, хэрэгжилт UNKNOWN:** read-only schema; deterministic risk нь AI-аас үл хамааран эцсийн хориг тавина. 401/429/timeout/bad data, NaN/Infinity/out-of-range confidence, future timestamp эсвэл хугацаа дууссан оролт → AI-ийн шинэ оролтын зөвлөгөө хүчингүй. Monitoring/protective exit нь тусдаа deterministic урсгал. Cache TTL, input hash, symbol/timeframe, model/prompt/schema version зөрвөл хэрэглэхгүй. Нэгдсэн quota, нууцлал, provider budget тусдаа шалгуур; төлбөртэй service/API зөвшөөрөөгүй. **Бүх acceptance case NOT RUN.** BYBE-ийн жишээ нь EBA-д интеграцлагдсаны нотолгоо биш.
- **05 UI чат:** өмнөхтэй ижил `Could not load this ChatGPT conversation`; дахин даалгавар очоогүй. Шинэ агент/горимоор орлуулаагүй. Дараах нь **Bybe-ийн баримтын draft**, A05-ын хариу гэж тооцохгүй.

### UI төлөвийн гэрээ — хүлээн авах шалгуурын draft (Bybe, NOT RUN)

Тусдаа [PR #150](https://github.com/enkhbat194/EBA-Trader/pull/150) нь **нээлттэй draft**, head `e0889fcfb1622cd8f43565bb6d71b168d90a474c`. [Арилжаа/түүхийн анхны HTML](https://github.com/enkhbat194/EBA-Trader/blob/e0889fcfb1622cd8f43565bb6d71b168d90a474c/web/index.html#L88-L99) нь 0/SAFE/0 PAPER утгатай, [heartbeat-ийн алдааны зам](https://github.com/enkhbat194/EBA-Trader/blob/e0889fcfb1622cd8f43565bb6d71b168d90a474c/web/scanner_heartbeat.js#L246-L269) нь Home-ийг reset хийдэг. Хэрэглэгчийн утсан дээрх үр дүн UNKNOWN.

1. **Анхны ачаалалт / reload:** Үнэлгээний хараахан ирээгүй тоог «— / Баталгаажаагүй» гэж үзүүл. Нүүр, Арилжаа, түүхэнд серверээс хүчинтэй тоо ирээгүй бол 0, SAFE эсвэл «байрлал алга» гэсэн эцсийн төлөв бүү үзүүл.
2. **OFFLINE / STALE / UNKNOWN:** Base snapshot-ийн age ба source time тусдаа. График, шинжилгээ, байрлал, түүх, судалгаа тус бүр тухайн өгөгдлийн төлөвөө харуулна. Хуучин snapshot харуулбал цагтай, «Хуучирсан» тэмдэгтэй; шинэ entry хориг, monitoring-ийн хамгийн сүүлд батлагдсан төлөв тусдаа; сервер тасарсан нь мониторинг зогссоны баталгаа биш.
3. **Reconnect / CONFIRMED ZERO:** Өмнөхээс шинэ, тухайн section-д хамаарах баталгаатай snapshot ирсний дараа л 0/баталгаатай төлөв гарна. Range/venue/mode зөв таарах, хоцорсон response шинэ response-г давхар бичихгүй, PAPER ба real боломжийг холихгүй.
4. **428×926 iPhone / PWA:** Таван цэс, Арилжааны түүх/Тохиргооны судалгааны зам; cold reload, offline, reconnect, confirmed zero; өнгөнөөс гадна текстээр ялгах. Эхний оролтыг зогсоох ба нээлттэй позицийн хяналтыг ялгах. Нийт acceptance: **шинэ тест 0**; код, PR, production өөрчлөөгүй.

Дараагийн алхам: зөвхөн өмнөх UI чат эргэж ачаалбал `COORD-UI-A05`-ыг нэг удаа өг. Хэрэгжилт, код өөрчлөлт, шинэ тест, release, 128 evaluation тусдаа зөвшөөрлийн босготой.

## 2026-12-12 09:26 (+08) — UI хөндлөн хяналт, баримтын үеийн хүлээлгэн өгөлт

- **A05 шинэ даалгавар BLOCKED:** энгийн чат “Could not load this ChatGPT conversation” хэвээр. Өмнөх A05 аудит хүчинтэй; энэ мөчлөгийн шинэ A05 хариу байхгүй.
- **A06 / COORD-UI-PEER-A06 — DONE (баримт):** Bybe-ийн UI draft-ыг тусдаа энгийн Risk QA чатаар хөндлөн шалгуулж, `COORD-UI-PEER-A06-REPORT` төгсгөлийн маркер ба дууссан хариуг баталгаажуулав. A05-ийн хариу биш. [Draft PR #150](https://github.com/enkhbat194/EBA-Trader/pull/150), head `e0889fcfb1622cd8f43565bb6d71b168d90a474c` дээрх эхийг хэрэглэсэн.
- **Нэмсэн хүлээн авах шалгуур:** (1) session солигдох, буруу account/scope, дараалал алдагдсан эсвэл future timestamp бүхий snapshot ирэхэд өмнөх/баталгаагүй өгөгдлийг SAFE эсвэл 0 болгохгүй; (2) offline үед monitoring явагдаж байна гэж баталгаагүйгээр үзүүлэхгүй; (3) таван цэсэд ижил төлөвийн дүрэм, 428×926 iPhone PWA дээр cold reload, offline, reconnect, баталгаатай 0 тус тус. **NOT RUN**; UI хэрэгжилт, production, бодит iPhone UNKNOWN.
- **Дараагийн бодит багц — зөвшөөрөл хүлээж байна:** A04 F01 атомар хадгалалт ба сэргэлт, F03 өгөгдлийн шинэ байдлын хамгаалалт; A07 F02 яг тухайн commit-ийн CI алдаа, F08 тусгаарласан smoke/restore; дараа нь A06 хараат бус баталгаажуулалт. UI/AI өөрчлөлт нь өгөгдлийн төлөвийн гэрээнээс хамаарна. Код өөрчлөөгүй, тест/бек-тест ажиллуулаагүй, merge/deploy/бодит арилжаа хийгээгүй. Release болон 128-ын үнэлгээ хаалттай хэвээр. Шинээр хуваарилах зөвшөөрөгдсөн баримтын ажил үлдээгүй.

## 2026-12-12 12:08 (+08) — Үндсэн удирдлага ба ажлын зааг

Энгийн ChatGPT дээр тусдаа **EBA Trader · Үндсэн удирдлага** чат үүсгэсэн. Энэ нь шинэ гүйцэтгэгч биш. `MAIN-COORD-HANDOFF-01`-ийн саналыг архитектурын A01 чатад `MAIN-ROLE-REVIEW-A01`-ээр хянуулаад, хариуг буцаан дамжуулсан; үндсэн чат `MAIN-HANDOFF-LOCK-01-ACK`-аар ажлын заагийг баталгаажуулсан. Чатууд шууд холбогдоогүй, Bybe дамжуулсан.

- **Нэг ажил = нэг ID, нэг эзэн, нэг хараат бус шалгагч.** A04 өгөгдлийн төлөв, API гэрээ, хадгалалт ба сэргээх логикийг хариуцна. A07 CI, ажиллагааны болон сэргээх нотолгоог хариуцна. Эдгээр нь тусдаа багц.
- A06 хараат бусаар шалгана; A01 архитектурын хамаарал, зөрчлийг нэгтгэнэ; Үндсэн удирдлага зөвхөн төлөв, шийдвэрээ тэмдэглэнэ. A05 зөвхөн дэлгэц, A03 зөвхөн зөвлөх AI, A02 зөвхөн судалгааны өгөгдлийн эх үүсвэрт ажиллана. Тэд A04-ийн гэрээг давхар зохиохгүй.
- Хэрэгжүүлэлт зөвшөөрөгдвөл A04 ба A07 зэрэг → A06 → A01 → Үндсэн удирдлага. Код, шинэ тест, merge/deploy, 128-ын үнэлгээ, бодит арилжаа эхлээгүй. 30 минутын хяналт түр зогссон хэвээр.

## 2026-12-12 — MAIN-DEBATE-01: A04/A07 дараалал

- R1: Bybe хуучин CI нотолгоо болон хадгалалтын бэлтгэлийг зэрэг явуулах санал гаргав. Үндсэн чат CI доголдол нийтлэг архитектурын шалтгаантай байж болох тул дахин ажиллах эрсдэлтэй гэж эсэргүүцэв.
- R2: Bybe position/event тусдаа commit нь эх кодоор бие даан батлагдсан ч CI шалтгаан UNKNOWN гэдгийг зөвшөөрч, A04-ийн одоогийн бичилт/сэргэлтийн баримтыг A07-ийн хуучин CI оношилгооноос тусгаарлав. Үндсэн чат зөвшөөрөв: нийтлэг архитектурын доголдол нотлогдвол A04-ийг түр зогсоож дахин хэлэлцэнэ; ижил SHA-тай нотолгоо хүртэл A06-ийн хэрэгжилтийн баталгаа, шинэ build smoke/restore хүлээнэ.
- **DEBATE-A04-WRITE-MAP — баримт DONE.** MARK, OPEN/CLOSE, restart/retry/replay ба legacy event ID/migration замуудын хяналтын жагсаалт гарсан. Бусад бичилтийн зам, runtime сэргэлт UNKNOWN.
- **DEBATE-A07-FAILED-STEPS — баримт DONE.** [Smoke](https://github.com/enkhbat194/EBA-Trader/actions/runs/34007250422) job 101416629585, [Inspect](https://github.com/enkhbat194/EBA-Trader/actions/runs/34007250459) job 101416629893-ийн унасан алхам батлагдсан. Нийтлэг холбоос нь production build-ийг таних шаардлага; нийтлэг үндсэн шалтгаан, A04-тэй холбоотой эсэх UNKNOWN. Шинэ тест хийгээгүй.
- Үр дүнг үндсэн чатанд дамжуулсан. Код, merge/deploy, бодит арилжаа, шинэ тест/backtest хийгээгүй. Дараагийн хэрэгжүүлэлт тусдаа зөвшөөрөлтэй; 30 минутын давталт сэргээгээгүй.

### CI нотолгооны боломжийг тулгасан

- Суурь `4c5724d897344a16f5277d469011f89611d55ab3`: хоёр failed job-ийн дэлгэрэнгүй логийн хүсэлт тус бүр **HTTP 410** (101416629585, 101416629893). Smoke, inspect, мөн амжилттай bundle run 34007250372-д GitHub Actions-ийн татах artifact жагсаалт хоосон. Энэ нь алдааны үндсэн шалтгаан, production дээр ажиллаж буй хувилбар, эсвэл хадгалалтын ажилтай хамаарлыг батлахгүй. Тэдгээрийг **UNKNOWN** хэвээр үлдээв. Хуучин CI-г дахин өдөөхгүй.
- Дараагийн дамжуулалтыг хялбарчлах зааг: 04 хадгалалт/сэргэлтийн үр дүн ба шалгалтын нотолгоог нэг хувилбарын ID-гаар бэлтгэнэ; 07 шинээр гарсан нотолгоог л нэмнэ; 06 ижил ID-тай үр дүнг хүлээж авна. Хурдны төлөө шалгах босгыг алгасахгүй. Одоогийн хүрээ код, шинэ тест, deploy, бодит арилжаа зөвшөөрөхгүй.

### F01 — Эбагийн зөвшөөрлөөр тусгаарласан хэрэгжүүлэлт

- Base `4c5724d897344a16f5277d469011f89611d55ab3`; **локал** commit `1d8c8ccddc7f51690881d7eee58c37f07a440a90` (GitHub рүү push хийгээгүй). Position, OPEN/MARK/CLOSE event, operation receipt нэг SQLite transaction. Retry ижил ID-гаар хуучин үр дүнгээ авна; зөрүүтэй өгөгдөл, хаагдсан байрлалыг дахин нээх хуучин MARK-ыг хориглоно. Legacy мөрүүд хадгалагдана, түүхэн давхардлыг буцаан засахгүй.
- **15/15 тусгаарласан тест PASS**, Ruff болон continuity guard PASS. Богино тестэд rollback, зэрэг retry, эвдрэлийн дараах сэргэлт, хуучин DB/entry signal хадгалалтыг хамруулсан. F03, production migration, multi-process engine coordination, release, 128 research NOT RUN. A06 хараат бус review PENDING. Сервер, үндсэн салбар, бодит арилжаанд хүрээгүй.

- **A06 хөндлөн хяналт — F01-EXCERPT-QA-A06:** ажлын гол кодын хэсэг, мөрүүдийг энгийн ChatGPT-д дамжуулсан; бүтэн diff хавсаргагдаагүй. Атомар transaction ба ижил ID-тай давталтын хамгаалалтыг нөхцөлтэй ACCEPT. Нэг сессийн тусдаа OPEN үйлдэл хоёр position ID үүсгэх боломжийг HIGH гэж авч үзсэн. Bybe `1d8c8cc` дээр хоёр engine instance-ийг нэг шинэ түр DB-н ижил хоосон session-ээс эхлүүлж шалгахад **2 OPEN мөр, 2 OPEN event** гарсан. Энэ нь бодит production тохиолдлын нотолгоо биш. Нэг сессийн идэвхтэй байрлалыг DB түвшинд хамгаалж, хуучин давхардалтай өгөгдөлтэй тулгарахад өгөгдөл устгалгүй хандах regression шаардлагатай. Нийт release/128 хаалттай; merge/deploy/бодит арилжаа хийгээгүй.

- **F01 давхар оролтын засвар:** локал commit `768b1c2e3c9ea564ae9449f01f2ed72ad42c9170` (push хийгээгүй). Хоёр engine нэг paper session-ээс зэрэг эхлэхэд нэг OPEN, нэг event; нөгөө engine эхнийхийг харна. Эхнийхийг хаасны дараа шинэ OPEN боломжтой. Хуучин давхар мөрийг устгахгүй, дээрээс нь дахин OPEN хийхгүй. **17/17** тусгаарласан тест, Ruff, continuity PASS. Энэ нь шинэ commit-ийн бүх төрлийн олон worker үйлдэл, production эсвэл бодит арилжааны баталгаа биш; эцсийн хөндлөн хяналт үлдсэн.

- **F01-REVISED-QA-768B1C2:** A06 тусдаа энгийн чатад кодын хэсгийг хянаж, зэрэг нээлтийн доголдол шалгасан замд засагдсаныг батлав. Харин хүчинтэй JSON боловч sessionKey байхгүй/хоосон/буруу төрлийн хуучин мөр шинэ оролтыг хаахгүй байсныг олсон. Bybe үүнийг локал `35fd10d49ad041ee2c8e81a3ac063d954e43e974` хувилбарт засаж, хуучин мөрийг өөрчлөлгүй ижил стратегийн шинэ оролтыг хаадаг болгосон. **20/20** тусгаарласан тест, Ruff, continuity PASS. A06 бүх код болон энэ сүүлчийн өөрчлөлтийг дахин шалгаагүй. Олон процессын хуучирсан MARK/CLOSE ба production ажиллагаа баталгаажаагүй; release/128 хаалттай. Push/merge/deploy/бодит арилжаа хийгээгүй.

- **F01-LEGACY-QA-35FD10D:** A06 сүүлийн SQL хэсгийг хянаж, хуучин нээлттэй бүртгэлийн sessionKey дутуу, хоосон, эсвэл буруу төрлийн үед шинэ оролтыг хаадаг засвар өмнөх олдворыг шийдсэнийг батлав. Түр ажлын хуулбар шинэ орчинд үлдээгүй тул өмнөх хадгалсан diff ба баримтаас кодыг сэргээж, хадгалагдах ажлын хавтаст кодын patch үлдээв (SHA-256 `8a6259fd8497fddf032830995bbb31981ffb6eef7bc5462bc1a7b87ec4e935ea`). Энэ нь хуучин commit-ийн объект биш; сэргээсэн хуулбарын **20/20** тест, Ruff PASS. A06 зөвхөн дамжуулсан хэсгийг хянасан; бүрэн аудит, production болон 128 үнэлгээ батлагдаагүй. Push, merge, deploy хийгээгүй.

- **MAIN-SYNC-F01-20 / A07-LINODE-READONLY-01:** Үндсэн удирдлага F01 (20/20, A06-ын хэсэгчилсэн хяналт), A02/A03 баримт, A05 хязгаарлалт, A07 серверийн үлдсэн шалгалтыг хүлээн авч бүртгэсэн. Гаднаас HTTPS үндсэн хуудас, sw.js, runner endpoint аль аль нь холболтын хугацаа хэтэрсэн; HTTP 503 нь Linode-ийн өөрийн хариу гэж батлагдаагүй. 07-ын дүгнэлт: дотоод runtime ба reverse proxy ажиллагааг зөвхөн уншиж ялгах, өмнөх build болон өгөгдөл сэргээгдэх нотолгоог тусад нь шалгах. Энэ нь зөвхөн төлөвлөгөө ба гадаад ажиглалт, сервер дотроос шалгаагүй. Шинэ F01 байрлуулаагүй, үндсэн шалтгаан UNKNOWN, release хаалттай.


## 2026-12-12 14:39 (+08) — MAIN-01: нэг чатын хэрэгжүүлэлт

- Эзэмшигчийн шинэ шийдвэр: долоон тусдаа ажлын чатын хуваарилалтыг цааш ашиглахгүй. EBA Trader MAIN чат нь ажлын нэг дарааллыг хариуцна. Өмнөх тайлан, нотолгоо хадгалагдана; хараат бус шалгалтын зарчим болон аюулгүй ажиллагааны хаалтууд хүчинтэй. Бусад чатын архивлалт/устгал хийгдээгүй.
- GitHub-ээс шалгасан main: `4c5724d897344a16f5277d469011f89611d55ab3`. Нээлттэй ганц PR: [#150](https://github.com/enkhbat194/EBA-Trader/pull/150), draft, head `e0889fcfb1622cd8f43565bb6d71b168d90a474c`, main-аас 2 commit ahead, 0 behind, 10 файл өөрчлөгдсөн. Дахин UI салбар үүсгэхгүй. Салбарын жагсаалтад 16 нэр байна; устгал хийгээгүй.
- F01 локал `35fd10d49ad041ee2c8e81a3ac063d954e43e974`-г GitHub commit API-аар авахад 422, commit олдсонгүй. Patch SHA-256 `8a6259fd8497fddf032830995bbb31981ffb6eef7bc5462bc1a7b87ec4e935ea`-тай файл Library/чатны хайлтаар олдоогүй. Өмнөх 20/20 нь тайлагнасан тусгаарласан үр дүн; main-д нэвтэрсэн, эсвэл одоо дахин ажилласан тест биш. Эх файлыг сэргээж чадахгүй бол main-аас шинээр хэрэгжүүлж, шинэ SHA, шинэ тестээр батлах шаардлагатай.
- Дараалал: (1) эх код ба хамаарлын зураглал, F01 patch сэргээх/шинэ тусгаарласан засвар; (2) runtime/HTTPS бодит нотолгоо, freshness ба recovery; (3) #150-ийг одоо байгаа API гэрээтэй тулгаж UI цөөлөх, худал SAFE/0 үзүүлэхгүй; (4) regression ба release-ийн нотолгоо. UI-д ховор хэрэглэгдэх судалгааг дэд хэсэгт хадгална; backend хамгаалалт, immutable evidence, судалгааны өгөгдлийг шууд устгахгүй.
- Шинэ тест, програмын код, merge/deploy, server mutation, 128 evaluation, бодит арилжаа энэ бүртгэлийн шинэчлэлтээр хийгдээгүй. Release/128/live хаалттай. Production алдааны шалтгаан UNKNOWN.


## MAIN-F01-REIMPLEMENT — 2026-12-12

- F01 шинэ хэрэгжүүлэлт: [draft PR #151](https://github.com/enkhbat194/EBA-Trader/pull/151), head `286091625a3c63d82dbb580433a0c73e9c099c03`, base `4c5724d897344a16f5277d469011f89611d55ab3`. Atomic API, OPEN/MARK/CLOSE интеграц, operation receipt, session duplicate guard, optimistic event revision, in-memory reconciliation, шинэ regression cases. Өмнөх 20/20-ын commit биш.
- 9 файл өөрчлөгдсөн: persistence.py, persistent_momentum.py, test_atomic_momentum_ledger.py, test_persistent_momentum.py ба 5 continuity файл. GitHub CI эхэлсэн: runtime 48943391915, hygiene 48943391964, progress proof 48943391956, bundle 48943391929, continuity 48943392025. Анхны ажиглалтаар бүгд IN_PROGRESS; шинэ тестийн PASS батлагдаагүй. Локал орчноос GitHub clone хийхэд DNS хандалтгүй.
- Дараагийн gate: exact-head CI-ийн үр дүн, хөндлөн review, бусад ledger бичигч ба олон процессын recovery/latency шалгалт. F03 freshness, production, UI #150, release болон 128 evaluation дуусаагүй. Main-д merge, deploy, бодит арилжаа хийгээгүй.


### MAIN — HTTPS diagnostic / F03 and UI prerequisites (2026-12-12)

- F01 draft PR #151 exact head 286091625a3c63d82dbb580433a0c73e9c099c03: five PR CI runs completed successfully, but [production progress proof](https://github.com/enkhbat194/EBA-Trader/actions/runs/48943391956) job 150533437463 logs state `productionReachable:false`, `observationComplete:false`, `proofMode:base-observation`, `CERTIFICATE_VERIFY_FAILED: self-signed certificate`. PASS is diagnostic-only; production build remains UNKNOWN. No TLS verification bypass.
- Canonical TLS scripts already exist: scripts/bootstrap_linode_public_https.sh and scripts/configure_linode_https.sh. Current host-side services, certificate chain, expiry, Certbot and nginx state must be checked via authorized Linode console; exact certificate failure source unknown. No server access/mutation performed. Read-only checks: git HEAD, local loopback health, systemd service status, certbot certificates, nginx -t, auto-update logs. Do not expose port 8000/8765.
- F03 source finding: momentum_engine.py L121–175,446–504 lacks verified candle interval continuity/freshness and couples candle retrieval to open-position monitoring; data_health.py arrival-age tracker alone is insufficient. Proposed implementation: separate exchange and receipt age, 1m/5m gaps/duplicates, stale signal blocks new entries and signal reversal, valid independent quote may still drive protective paper exits, invalid/stale quote blocks price-dependent writes and reports unavailable monitoring. Limits and API compatibility require tests; not implemented here.
- UI draft PR #150 has five main tabs; history and research secondary. HTML L91/L98 still defaults to 0/SAFE/0 PAPER and requires correction. Preserve research data and protections, hide nonessential display. No UI changes in this checkpoint. Release/128/live remain locked.
