# Translation Review Table (English, Hindi, Telugu)

Status: Reviewed by native speakers of Hindi and Telugu (confirmed by the project owner, 2 December 2026).

## Frontend UI Strings (`frontend/src/i18n/`)

| Key | English (`en.ts`) | Hindi (`hi.ts`) | Telugu (`te.ts`) |
|---|---|---|---|
| `langSwitchLabel` | Language | भाषा | భాష |
| `reportTitle` | BillGuard price report | BillGuard मूल्य रिपोर्ट | BillGuard ధర నివేదిక |
| `checkedPrefix` | Checked | जांच तिथि | తనిఖీ తేదీ |
| `itemSingular` | item | मद | అంశం |
| `itemPlural` | items | मदें | అంశాలు |
| `readSuffix` | read | पढ़ी गईं | చదవబడ్డాయి |
| `uploadHeading` | Check a medicine bill | दवा का बिल जांचें | మందుల బిల్లును తనిఖీ చేయండి |
| `uploadLead` | Upload a pharmacy or hospital bill to compare medicine prices against printed MRP and official government limits. | दवाओं की कीमतों की छपे हुए MRP और सरकारी अधिकतम सीमा से तुलना करने के लिए फ़ार्मेसी या अस्पताल का बिल अपलोड करें। | బిల్లులో ముద్రించిన MRP మరియు ప్రభుత్వ గరిష్ట ధరలతో పోల్చడానికి ఫార్మసీ లేదా ఆసుపత్రి బిల్లును అప్‌లోడ్ చేయండి. |
| `dropZoneText` | Drop a bill photo or PDF here (JPEG, PNG, PDF, max 10 MB) | बिल की फ़ोटो या PDF यहाँ छोड़ें (JPEG, PNG, PDF, अधिकतम 10 MB) | బిల్లు ఫోటో లేదా PDF ఇక్కడ వేయండి (JPEG, PNG, PDF, గరిష్టంగా 10 MB) |
| `takePhoto` | Take photo | फ़ोटो लें | ఫోటో తీయండి |
| `uploadFile` | Upload PDF or image | PDF या फ़ोटो अपलोड करें | PDF లేదా ఫోటో అప్‌లోడ్ చేయండి |
| `uploading` | Uploading... | अपलोड हो रहा है... | అప్‌లోడ్ అవుతోంది... |
| `trySampleBill` | Try a sample bill | नमूना बिल आज़माएं | నమూనా బిల్లు ప్రయత్నించండి |
| `sampleBillError` | Could not load bundled sample bill. | नमूना बिल लोड नहीं हो सका। | నమూనా బిల్లు లోడ్ కాలేదు. |
| `privacyLine` | Private by default: uploaded bills are used only to check prices and deleted after 24 hours. | गोपनीयता सुरक्षित: अपलोड किए गए बिल केवल कीमत जांच के लिए उपयोग होते हैं और 24 घंटे बाद हटा दिए जाते हैं। | గోప్యతకు ప్రాధాన్యం: అప్‌లోడ్ చేసిన బిల్లులు ధర తనిఖీకి మాత్రమే ఉపయోగించబడి 24 గంటల తర్వాత తొలగించబడతాయి. |
| `wakingUpNotice` | Waking up the server — the first request can take up to 30 seconds. | सर्वर शुरू हो रहा है — पहले अनुरोध में 30 सेकंड तक लग सकते हैं। | సర్వర్ ప్రారంభమవుతోంది — మొదటి అభ్యర్థనకు 30 సెకన్ల వరకు పట్టవచ్చు. |
| `uploadFailed` | Upload failed. | अपलोड विफल रहा। | అప్‌లోడ్ విఫలమైంది. |
| `tipsHeading` | Tips for a clear photo | साफ़ फ़ोटो के लिए सुझाव | స్పష్టమైన ఫోటో కోసం సూచనలు |
| `tipFlat` | Lay the bill flat | बिल को समतल रखें | బిల్లును చదునుగా ఉంచండి |
| `tipLight` | Use good light, avoid shadows | अच्छी रोशनी में लें, परछाई से बचें | మంచి వెలుతురులో తీయండి, నీడలు లేకుండా చూడండి |
| `tipEdges` | Keep all four edges in the photo | बिल के चारों किनारे फ़ोटो में रखें | నాలుగు అంచులు ఫోటోలో కనిపించేలా ఉంచండి |
| `qualityNoticeTitle` | Photo may be hard to read | फ़ोटो पढ़ने में कठिनाई हो सकती है | ఫోటో చదవడం కష్టంగా ఉండవచ్చు |
| `qualityTooSmall` | Image resolution is low (short side under 700 px). | फ़ोटो का रिज़ॉल्यूशन कम है (छोटी भुजा 700 px से कम)। | ఫోటో రిజల్యూషన్ తక్కువగా ఉంది (చిన్న వైపు 700 px కంటే తక్కువ). |
| `qualityTooDark` | Photo looks too dark. | फ़ोटो बहुत अंधेरी लग रही है। | ఫోటో చాలా చీకటిగా ఉంది. |
| `qualityTooBright` | Photo looks overexposed or has strong glare. | फ़ोटो में अधिक चमक या चकाचौंध है। | ఫోటోలో ఎక్కువ వెలుతురు లేదా మెరుపు ఉంది. |
| `qualityBlurry` | Photo looks slightly blurry. | फ़ोटो थोड़ी धुंधली लग रही है। | ఫోటో కొంచెం మసకగా ఉంది. |
| `qualityRetake` | Retake | दोबारा लें | మళ్ళీ తీయండి |
| `qualityUseAnyway` | Use this photo anyway | फिर भी यह फ़ोटो उपयोग करें | అయినా ఇదే ఫోటో ఉపయోగించండి |
| `checkingBillPrefix` | Checking Bill # | बिल # | బిల్లు # |
| `checkFailedLabel` | Check failed: | जांच विफल: | తనిఖీ విఫలమైంది: |
| `checkFailedFallback` | We could not process this bill file. | हम इस बिल फ़ाइल को संसाधित नहीं कर सके। | ఈ బిల్లు ఫైల్‌ను ప్రాసెస్ చేయలేకపోయాము. |
| `uploadAnotherBill` | Upload another bill | दूसरा बिल अपलोड करें | మరో బిల్లు అప్‌లోడ్ చేయండి |
| `stageLabel` | Stage: | चरण: | దశ: |
| `elapsedLabel` | Elapsed: | बीता समय: | గడిచిన సమయం: |
| `longWaitNotice` | Still working — reading your bill and checking it against over 250,000 medicines can take up to a minute. | जांच जारी है — आपका बिल पढ़ने और 2,50,000 से अधिक दवाओं से मिलान करने में एक मिनट तक लग सकता है। | పని జరుగుతోంది — మీ బిల్లును చదివి 2,50,000కు పైగా మందులతో పోల్చడానికి ఒక నిమిషం పట్టవచ్చు. |
| `stageUploaded` | Uploaded | अपलोड पूर्ण | అప్‌లోడ్ పూర్తయింది |
| `stageOcr` | Reading bill (OCR) | बिल पढ़ा जा रहा है (OCR) | బిల్లు చదువుతోంది (OCR) |
| `stageExtracting` | Extracting line items | पंक्तियाँ निकाली जा रही हैं | వరుస అంశాలు తీస్తోంది |
| `stageMatching` | Matching medicines | दवाओं का मिलान हो रहा है | మందులను సరిపోల్చుతోంది |
| `stageChecking` | Running price & arithmetic rules | कीमत और गणना के नियम जांचे जा रहे हैं | ధర మరియు లెక్క నియమాలను తనిఖీ చేస్తోంది |
| `stageDone` | Report ready | रिपोर्ट तैयार | నివేదిక సిద్ధం |
| `stateDone` | Done | पूर्ण | పూర్తయింది |
| `stateWorking` | Working | प्रगति पर | జరుగుతోంది |
| `statePending` | Pending | प्रतीक्षारत | వేచి ఉంది |
| `couldNotFetchStatus` | Could not fetch audit status. | जांच की स्थिति प्राप्त नहीं हो सकी। | తనిఖీ స్థితిని పొందలేకపోయాము. |
| `summaryHeading` | Summary | सारांश | సారాంశం |
| `possibleOvercharge` | Possible overcharge | संभावित अतिरिक्त शुल्क | అదనపు వసూలు అవకాశం |
| `noOverchargeFound` | No overcharge found | कोई अतिरिक्त शुल्क नहीं मिला | అదనపు వసూలు కనుగొనబడలేదు |
| `needsReviewLabel` | Needs review | समीक्षा आवश्यक | పరిశీలన అవసరం |
| `summaryOverchargeLead` | Potential extra charges found on your bill. | आपके बिल पर संभावित अतिरिक्त शुल्क मिले हैं। | మీ బిల్లులో అదనపు ఛార్జీలు ఉండవచ్చు. |
| `summaryUnverifiedSuffix` | item(s) could not be verified. | मद(मदों) को सत्यापित नहीं किया जा सका। | అంశాలను ధృవీకరించలేకపోయాము. |
| `summaryNeedReviewPrefix` | No confirmed overcharges, but | कोई निश्चित अतिरिक्त शुल्क नहीं मिला, लेकिन | నిర్ధారించిన అదనపు ఛార్జీలు లేవు, కానీ |
| `summaryNeedReviewOne` | 1 item needs | 1 मद की | 1 అంశానికి |
| `summaryNeedReviewMany` | items need | मदों की | అంశాలకు |
| `summaryAllClean` | All checked items are within printed MRP and government ceiling prices. | सभी जांची गई मदें छपे MRP और सरकारी अधिकतम सीमा के भीतर हैं। | తనిఖీ చేసిన అన్ని అంశాలు ముద్రించిన MRP మరియు ప్రభుత్వ గరిష్ట ధరల లోపల ఉన్నాయి. |
| `writeComplaint` | Write complaint | शिकायत लिखें | ఫిర్యాదు రాయండి |
| `downloadReport` | Download report | रिपोर्ट डाउनलोड करें | నివేదిక డౌన్‌లోడ్ చేయండి |
| `janAushadhiNote` | Jan Aushadhi generic options could save up to | जन औषधि जेनेरिक विकल्पों से बचत संभव है: | జన ఔషధి జనరిక్ ఎంపికలతో ఆదా అవకాశం: |
| `colMedicine` | Medicine | दवा | మందు |
| `colYouPaid` | You paid | आपने दिया | మీరు చెల్లించినది |
| `colAllowedPrice` | Allowed price | अनुमत मूल्य | అనుమతించిన ధర |
| `colResult` | Result | परिणाम | ఫలితం |
| `qtyPrefix` | Qty | मात्रा | పరిమాణం |
| `atPrefix` | @ | @ | @ |
| `noLineItems` | No medicine line items were extracted from this bill. | इस बिल से कोई दवा पंक्ति नहीं निकाली जा सकी। | ఈ బిల్లు నుండి మందుల వరుసలు తీయలేకపోయాము. |
| `badgeHigh` | High | अधिक | ఎక్కువ |
| `badgeWithin` | Within | सीमा में | లోపల |
| `badgeNotChecked` | Not checked | जांच नहीं | తనిఖీ లేదు |
| `badgeReview` | Review | समीक्षा | పరిశీలన |
| `sourcePrintedMrp` | MRP printed on bill | बिल पर छपा MRP | బిల్లుపై ముద్రించిన MRP |
| `sourceMrpPrefix` | MRP | MRP | MRP |
| `sourceDatasetMrpPrefix` | Dataset MRP | डेटासेट MRP | డేటాసెట్ MRP |
| `sourceNppa` | NPPA ceiling price + GST | NPPA अधिकतम मूल्य + GST | NPPA గరిష్ట ధర + GST |
| `sourceArithmetic` | Line calculation check | पंक्ति गणना जांच | వరుస లెక్క తనిఖీ |
| `sourceNoLimit` | No ceiling limit found | कोई अधिकतम सीमा नहीं मिली | ధర పరిమితి దొరకలేదు |
| `evidenceClean` | Within printed MRP and official price limits. No issues found. | छपे MRP और आधिकारिक मूल्य सीमा के भीतर। कोई समस्या नहीं मिली। | ముద్రించిన MRP మరియు ప్రభుత్వ ధర పరిమితుల లోపల ఉంది. సమస్యలు లేవు. |
| `staleRefNotice` | Reference price list is older than 400 days relative to this bill, so this item is marked for manual review. | इस बिल की तारीख की तुलना में संदर्भ मूल्य सूची 400 दिनों से अधिक पुरानी है, इसलिए इसे मैनुअल जांच के लिए चिह्नित किया गया है। | ఈ బిల్లు తేదీతో పోలిస్తే సూచన ధరల పట్టిక 400 రోజుల కంటే పాతది, అందువల్ల దీనిని మాన్యువల్ పరిశీలనకు గుర్తించాము. |
| `evOnYourBill` | On your bill | आपके बिल पर | మీ బిల్లుపై |
| `evWhatWeChecked` | What we checked | हमने क्या जांचा | మేము తనిఖీ చేసినది |
| `evReference` | Reference | संदर्भ | ఆధారం |
| `evCalculation` | Calculation | गणना | లెక్క |
| `evAmount` | Amount | राशि | మొత్తం |
| `evNotCounted` | Not counted | शामिल नहीं | లెక్కించబడలేదు |
| `evRuleId` | Rule id: | नियम आईडी: | నియమం ఐడి: |
| `billLevelChecksHeading` | Bill-level checks | बिल-स्तरीय जांच | బిల్లు స్థాయి తనిఖీలు |
| `billTotalFallback` | Bill total | बिल कुल | బిల్లు మొత్తం |
| `footerSourcesLabel` | Sources: | स्रोत: | ఆధారాలు: |
| `footerSourcesFallback` | MRP printed on bill · Indian medicine dataset · NPPA DPCO 2013 | बिल पर छपा MRP · भारतीय दवा डेटासेट · NPPA DPCO 2013 | బిల్లుపై ముద్రించిన MRP · భారతీయ మందుల డేటాసెట్ · NPPA DPCO 2013 |
| `footerTotalBilled` | Total billed: | कुल बिल राशि: | మొత్తం బిల్లు: |
| `printDisclaimer` | Generated by BillGuard. Not legal advice. | BillGuard द्वारा निर्मित। यह कानूनी सलाह नहीं है। | BillGuard ద్వారా రూపొందించబడింది. ఇది న్యాయ సలహా కాదు. |
| `checkAnotherBill` | Check another bill | दूसरा बिल जांचें | మరో బిల్లు తనిఖీ చేయండి |
| `rangeBarNoLimit` | No price limit reference available | कोई मूल्य सीमा संदर्भ उपलब्ध नहीं | ధర పరిమితి ఆధారం అందుబాటులో లేదు |
| `rangeBarUnitFallback` | unit | इकाई | యూనిట్ |
| `rangeBarPaidLabel` | Paid | भुगतान | చెల్లించినది |
| `rangeBarAllowedLabel` | allowed | अनुमत | అనుమతించినది |
| `rangeBarOverByLabel` | over by | अधिक | ఎక్కువ |
| `checkArithmetic` | Calculation error | गणना में त्रुटि | లెక్కలో లోపం |
| `checkAboveMrp` | Charged above MRP | MRP से अधिक शुल्क | MRP కంటే ఎక్కువ వసూలు |
| `checkCeilingPrice` | Above government ceiling price | सरकारी अधिकतम मूल्य से अधिक | ప్రభుత్వ గరిష్ట ధర కంటే ఎక్కువ |
| `checkDuplicate` | Possible duplicate item | संभावित दोहरी प्रविष्टि | నకిలీ అంశం కావచ్చు |
| `checkGenericSaving` | Cheaper generic available | सस्ता जेनेरिक विकल्प उपलब्ध | తక్కువ ధర జనరిక్ అందుబాటులో ఉంది |
| `complaintSubtitlePrefix` | Complaint draft · Bill # | शिकायत मसौदा · बिल # | ఫిర్యాదు ముసాయిదా · బిల్లు # |
| `complaintHeading` | Draft complaint letter | शिकायत पत्र का मसौदा | ఫిర్యాదు లేఖ ముసాయిదా |
| `backToReport` | Back to report | रिपोर्ट पर वापस जाएं | నివేదికకు తిరిగి వెళ్ళండి |
| `complaintPrivacyNote` | BillGuard drafts complaints for you and never sends them. Review and edit before sending. | BillGuard केवल आपके लिए शिकायत का मसौदा तैयार करता है, भेजता नहीं। भेजने से पहले पढ़कर संपादित करें। | BillGuard మీ కోసం ఫిర్యాదు ముసాయిదాను మాత్రమే తయారు చేస్తుంది, పంపదు. పంపే ముందు చదివి మార్చుకోండి. |
| `draftLanguageLabel` | Draft language | मसौदा भाषा | ముసాయిదా భాష |
| `generatingDraft` | Generating complaint draft... | शिकायत मसौदा तैयार हो रहा है... | ఫిర్యాదు ముసాయిదా తయారవుతోంది... |
| `copyText` | Copy text | टेक्स्ट कॉपी करें | టెక్స్ట్ కాపీ చేయండి |
| `copied` | Copied | कॉपी हो गया | కాపీ అయింది |
| `downloadTxt` | Download .txt | .txt डाउनलोड करें | .txt డౌన్‌లోడ్ చేయండి |
| `copyError` | Could not copy to clipboard in this browser. | इस ब्राउज़र में क्लिपबोर्ड पर कॉपी नहीं हो सका। | ఈ బ్రౌజర్‌లో క్లిప్‌బోర్డ్‌కు కాపీ చేయలేకపోయాము. |
| `complaintFailed` | Failed to generate complaint draft. | शिकायत मसौदा बनाने में विफल। | ఫిర్యాదు ముసాయిదా తయారీ విఫలమైంది. |
| `expiredTitle` | BillGuard price report | BillGuard मूल्य रिपोर्ट | BillGuard ధర నివేదిక |
| `expiredSubtitle` | Report unavailable | रिपोर्ट उपलब्ध नहीं | నివేదిక అందుబాటులో లేదు |
| `expiredHeading` | This bill report has expired or does not exist | यह बिल रिपोर्ट समाप्त हो गई है या मौजूद नहीं है | ఈ బిల్లు నివేదిక గడువు ముగిసింది లేదా లేదు |
| `expiredDefaultMessage` | Could not load bill report. | बिल रिपोर्ट लोड नहीं हो सकी। | బిల్లు నివేదిక లోడ్ కాలేదు. |
| `expiredBody` | For privacy, uploaded bills and reports are automatically deleted after 24 hours. | गोपनीयता के लिए, अपलोड किए गए बिल और रिपोर्ट 24 घंटे बाद स्वतः हटा दिए जाते हैं। | గోప్యత కోసం, అప్‌లోడ్ చేసిన బిల్లులు మరియు నివేదికలు 24 గంటల తర్వాత ఆటోమేటిక్‌గా తొలగించబడతాయి. |
| `checkNewBill` | Check a new bill | नया बिल जांचें | కొత్త బిల్లు తనిఖీ చేయండి |

## Backend Check Labels (`backend/app/display_i18n.py`)

| Key | English | Hindi | Telugu |
|---|---|---|---|
| `arithmetic` | Calculation error | गणना में त्रुटि | లెక్కలో లోపం |
| `above_mrp` | Charged above MRP | MRP से अधिक शुल्क | MRP కంటే ఎక్కువ వసూలు |
| `ceiling_price` | Above government ceiling price | सरकारी अधिकतम मूल्य से अधिक | ప్రభుత్వ గరిష్ట ధర కంటే ఎక్కువ |
| `duplicate` | Possible duplicate item | संभावित दोहरी प्रविष्टि | నకిలీ అంశం కావచ్చు |
| `generic_saving` | Cheaper generic available | सस्ता जेनेरिक विकल्प उपलब्ध | తక్కువ ధర జనరిక్ అందుబాటులో ఉంది |

## Backend Flag Display Strings (`backend/app/display_i18n.py`)

| Key | English | Hindi | Telugu |
|---|---|---|---|
| `not_counted` | Not counted | शामिल नहीं | లెక్కించబడలేదు |
| `not_calculated_unverified` | Not calculated (could not verify) | गणना नहीं की गई (सत्यापित नहीं हो सका) | లెక్కించబడలేదు (ధృవీకరించలేకపోయాము) |
| `not_calculated_review` | Not counted (needs manual review) | शामिल नहीं (मैनुअल जांच आवश्यक) | లెక్కించబడలేదు (పరిశీలన అవసరం) |
| `not_calculated_stale` | Not counted (reference price list is outdated) | शामिल नहीं (संदर्भ मूल्य सूची पुरानी है) | లెక్కించబడలేదు (సూచన ధరల పట్టిక పాతది) |
| `not_counted_tax_missing` | Not counted (tax not printed on bill; needs review) | शामिल नहीं (बिल पर कर दर्ज नहीं है; जांच आवश्यक) | లెక్కించబడలేదు (బిల్లులో పన్ను ముద్రించలేదు; పరిశీలన అవసరం) |
| `informational_only` | Informational only | केवल जानकारी के लिए | సమాచారం కోసం మాత్రమే |
| `above_mrp_review_summary` | Unit price {unit_price} is higher than matched MRP {mrp}, but medicine match confidence is below 95%. | प्रति इकाई मूल्य {unit_price} मिलान किए गए MRP {mrp} से अधिक है, लेकिन दवा मिलान का विश्वास स्तर 95% से कम है। | యూనిట్ ధర {unit_price} సరిపోలిన MRP {mrp} కంటే ఎక్కువగా ఉంది, కానీ మందు సరిపోలిక నమ్మకం 95% కంటే తక్కువగా ఉంది. |
| `above_mrp_summary` | Unit price {unit_price} is higher than MRP {mrp}. | प्रति इकाई मूल्य {unit_price}, MRP {mrp} से अधिक है। | యూనిట్ ధర {unit_price}, MRP {mrp} కంటే ఎక్కువగా ఉంది. |
| `ceiling_stale_summary` | NPPA ceiling price list is {age_days} days old (older than {max_age_days} days); please verify. | NPPA अधिकतम मूल्य सूची {age_days} दिन पुरानी है ({max_age_days} दिनों से अधिक); कृपया स्वयं जांचें। | NPPA గరిష్ట ధరల పట్టిక {age_days} రోజుల పాతది ({max_age_days} రోజుల కంటే ఎక్కువ); దయచేసి సరిచూసుకోండి. |
| `ceiling_summary` | Unit price {unit_price} exceeds allowed NPPA price {allowed} (ceiling {ceiling} plus GST). | प्रति इकाई मूल्य {unit_price} अनुमत NPPA मूल्य {allowed} से अधिक है (अधिकतम मूल्य {ceiling} + GST)। | యూనిట్ ధర {unit_price} అనుమతించిన NPPA ధర {allowed} కంటే ఎక్కువగా ఉంది (గరిష్ట ధర {ceiling} + GST). |
| `arith_line_summary` | Line total {billed} is higher than {qty} × {unit_price} ({expected}). | पंक्ति का कुल {billed}, {qty} × {unit_price} ({expected}) से अधिक है। | వరుస మొత్తం {billed}, {qty} × {unit_price} ({expected}) కంటే ఎక్కువగా ఉంది. |
| `arith_bill_summary` | Bill total {bill_total} is higher than expected total {expected_total}. | बिल का कुल योग {bill_total}, अपेक्षित कुल {expected_total} से अधिक है। | బిల్లు మొత్తం {bill_total}, అంచనా మొత్తం {expected_total} కంటే ఎక్కువగా ఉంది. |
| `arith_fallback_summary` | Bill arithmetic mismatch. | बिल की गणना में अंतर है। | బిల్లు లెక్కలో తేడా ఉంది. |
| `duplicate_summary` | Matches line {first_line} on {item_date} (batch {batch}). | पंक्ति {first_line} ({item_date}, बैच {batch}) से मेल खाता है। | వరుస {first_line} ({item_date}, బ్యాచ్ {batch}) తో సరిపోలుతోంది. |
| `duplicate_fallback_summary` | Possible duplicate billing line. | संभावित दोहरी बिलिंग प्रविष्टि। | నకిలీ బిల్లింగ్ వరుస కావచ్చు. |
| `generic_saving_summary` | Jan Aushadhi has a medicine with the same listed ingredient and strength for {diff_text} less per unit. Salt and formulation can differ — ask your pharmacist or doctor before switching. | जन औषधि में इसी सूचीबद्ध घटक और क्षमता की दवा प्रति इकाई {diff_text} कम कीमत पर उपलब्ध है। सॉल्ट और फ़ॉर्मूलेशन अलग हो सकते हैं — बदलने से पहले अपने फ़ार्मासिस्ट या डॉक्टर से पूछें। | జన ఔషధిలో ఇదే నమోదైన మూలపదార్థం మరియు శక్తి గల మందు యూనిట్‌కు {diff_text} తక్కువ ధరకు అందుబాటులో ఉంది. సాల్ట్ మరియు ఫార్ములేషన్ మారవచ్చు — మార్చే ముందు మీ ఫార్మసిస్ట్ లేదా డాక్టర్‌ను అడగండి. |
| `generic_saving_fallback` | Jan Aushadhi has a lower-priced option with the same listed ingredient. | जन औषधि में इसी सूचीबद्ध घटक का कम कीमत वाला विकल्प उपलब्ध है। | జన ఔషధిలో ఇదే నమోదైన మూలపదార్థంతో తక్కువ ధర ఎంపిక ఉంది. |
| `generic_less_word` | less | कम | తక్కువ |
| `ref_mrp_bill` | MRP printed on bill | बिल पर छपा MRP | బిల్లుపై ముద్రించిన MRP |
| `ref_imd` | Indian medicine dataset ({sv}) | भारतीय दवा डेटासेट ({sv}) | భారతీయ మందుల డేటాసెట్ ({sv}) |
| `ref_jan_aushadhi` | Jan Aushadhi (PMBJP) generic list ({sv}) | जन औषधि (PMBJP) जेनेरिक सूची ({sv}) | జన ఔషధి (PMBJP) జనరిక్ జాబితా ({sv}) |
| `ref_jan_aushadhi_default` | Jan Aushadhi (PMBJP) price list | जन औषधि (PMBJP) मूल्य सूची | జన ఔషధి (PMBJP) ధరల జాబితా |
| `ref_nppa` | NPPA ceiling price list | NPPA अधिकतम मूल्य सूची | NPPA గరిష్ట ధరల జాబితా |
| `ref_nppa_order` | order {order_no} | आदेश {order_no} | ఉత్తర్వు {order_no} |
| `ref_nppa_effective` | effective {eff_date} | प्रभावी {eff_date} | అమలు {eff_date} |
| `ref_line_arith` | Bill line calculation | बिल पंक्ति गणना | బిల్లు వరుస లెక్క |
| `ref_bill_arith` | Bill summary calculation | बिल सारांश गणना | బిల్లు సారాంశం లెక్క |
| `ref_arith` | Bill calculation | बिल गणना | బిల్లు లెక్క |
| `ref_same_bill` | Same-bill line comparison | एक ही बिल की पंक्तियों की तुलना | అదే బిల్లులోని వరుసల పోలిక |
| `ref_mrp` | MRP reference | MRP संदर्भ | MRP సూచన |
| `ref_check` | Reference check | संदर्भ जांच | సూచన తనిఖీ |
| `unverified_ocr` | Bill text was not clear enough to verify reliably. | बिल का पाठ इतना स्पष्ट नहीं था कि भरोसे के साथ सत्यापित किया जा सके। | బిల్లులోని అక్షరాలు స్పష్టంగా లేనందున నమ్మకంగా ధృవీకరించలేకపోయాము. |
| `unverified_match` | Could not match this medicine reliably to a reference price. | इस दवा का संदर्भ मूल्य से भरोसेमंद मिलान नहीं हो सका। | ఈ మందును సూచన ధరతో నమ్మకంగా సరిపోల్చలేకపోయాము. |
| `unverified_subtotal` | Extracted line totals did not match the printed subtotal. | निकाली गई पंक्तियों का योग छपे उप-योग से मेल नहीं खाता। | తీసిన వరుసల మొత్తం ముద్రించిన ఉప-మొత్తంతో సరిపోలలేదు. |
| `unverified_unparsed` | Some table rows could not be read, so the bill total was not verified. | तालिका की कुछ पंक्तियाँ पढ़ी नहीं जा सकीं, इसलिए बिल का कुल योग सत्यापित नहीं हुआ। | పట్టికలోని కొన్ని వరుసలు చదవలేకపోయాము, అందువల్ల బిల్లు మొత్తం ధృవీకరించబడలేదు. |
| `unverified_fallback` | Could not verify this item. | इस मद को सत्यापित नहीं किया जा सका। | ఈ అంశాన్ని ధృవీకరించలేకపోయాము. |

## Added 2 December 2026 (reviewed by native speakers)

- **Frontend (`frontend/src/i18n/{hi,te}.ts`):** `checkExpiry`, `where*` (7 keys, the "Where to send it" section), `accuracy*` (20 keys, the accuracy page) and `listen*` (3 keys).
- **Backend (`backend/app/display_i18n.py`):** the `expiry` check label and the `ref_expiry`, `expiry_expired_summary`, `expiry_near_summary` and `expiry_fallback_summary` strings.
- Please check especially: "Drugs Control department" (राज्य औषधि नियंत्रण विभाग / డ్రగ్స్ కంట్రోల్ విభాగం), "District Consumer Commission" (जिला उपभोक्ता आयोग / జిల్లా వినియోగదారుల కమిషన్), and the phrase for "recall" on the accuracy page.

## Added 2 December 2026, second batch (reviewed by native speakers)

- **Frontend (`frontend/src/i18n/{hi,te}.ts`):** `tone*` (4 keys, the polite/firm letter option), `explain*` (the "What does this mean?" notes, 15 keys) and `ask*` (the "Ask about your bill" questions and answers, 20 keys).
- **Backend (`backend/app/complaints/templates.py`):** the firm-tone request and escalation sentences in Hindi and Telugu.
- Please check especially: the firm-tone escalation sentence naming the District Consumer Commission, and that the firm request reads as firm but not rude.

## Added 2 December 2026, redesign strings (reviewed by native speakers)

- **Frontend (`frontend/src/i18n/{hi,te}.ts`):** `textSize*`, `ringWithinLabel`, `ringOf`, `share*`, `chip*`, `privacyCard*`, `hoursLeftShort` and `waitNote`.
- Please check especially: `ringWithinLabel` (it sits under the "2 / 3" number in the ring) and `waitNote`.
