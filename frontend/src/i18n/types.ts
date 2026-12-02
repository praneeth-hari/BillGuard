export type Lang = "en" | "hi" | "te";

export interface Messages {
  // Header & Language Switch
  langSwitchLabel: string;
  reportTitle: string;
  checkedPrefix: string;
  itemSingular: string;
  itemPlural: string;
  readSuffix: string;

  // Upload screen
  uploadHeading: string;
  uploadLead: string;
  dropZoneText: string;
  takePhoto: string;
  uploadFile: string;
  uploading: string;
  trySampleBill: string;
  sampleBillError: string;
  privacyLine: string;
  wakingUpNotice: string;
  uploadFailed: string;

  // Photo tips & quality check (Part 2)
  tipsHeading: string;
  tipFlat: string;
  tipLight: string;
  tipEdges: string;
  qualityNoticeTitle: string;
  qualityTooSmall: string;
  qualityTooDark: string;
  qualityTooBright: string;
  qualityBlurry: string;
  qualityRetake: string;
  qualityUseAnyway: string;

  // Progress screen
  checkingBillPrefix: string;
  checkFailedLabel: string;
  checkFailedFallback: string;
  uploadAnotherBill: string;
  stageLabel: string;
  elapsedLabel: string;
  longWaitNotice: string;
  stageUploaded: string;
  stageOcr: string;
  stageExtracting: string;
  stageMatching: string;
  stageChecking: string;
  stageDone: string;
  stateDone: string;
  stateWorking: string;
  statePending: string;
  couldNotFetchStatus: string;

  // Results screen
  summaryHeading: string;
  possibleOvercharge: string;
  noOverchargeFound: string;
  needsReviewLabel: string;
  summaryOverchargeLead: string;
  summaryUnverifiedSuffix: string;
  summaryNeedReviewPrefix: string;
  summaryNeedReviewOne: string;
  summaryNeedReviewMany: string;
  summaryAllClean: string;
  writeComplaint: string;
  downloadReport: string;
  janAushadhiNote: string;
  colMedicine: string;
  colYouPaid: string;
  colAllowedPrice: string;
  colResult: string;
  qtyPrefix: string;
  atPrefix: string;
  noLineItems: string;
  badgeHigh: string;
  badgeWithin: string;
  badgeNotChecked: string;
  badgeReview: string;
  sourcePrintedMrp: string;
  sourceMrpPrefix: string;
  sourceDatasetMrpPrefix: string;
  sourceNppa: string;
  sourceArithmetic: string;
  sourceNoLimit: string;
  evidenceClean: string;
  staleRefNotice: string;
  evOnYourBill: string;
  evWhatWeChecked: string;
  evReference: string;
  evCalculation: string;
  evAmount: string;
  evNotCounted: string;
  billLevelChecksHeading: string;
  billTotalFallback: string;
  footerSourcesLabel: string;
  footerSourcesFallback: string;
  footerTotalBilled: string;
  printDisclaimer: string;
  checkAnotherBill: string;
  rangeBarNoLimit: string;
  rangeBarUnitFallback: string;
  rangeBarPaidLabel: string;
  rangeBarAllowedLabel: string;
  rangeBarOverByLabel: string;

  // Check titles fallback
  checkArithmetic: string;
  checkAboveMrp: string;
  checkCeilingPrice: string;
  checkDuplicate: string;
  checkGenericSaving: string;
  checkExpiry: string;

  // Complaint screen
  complaintSubtitlePrefix: string;
  complaintHeading: string;
  backToReport: string;
  complaintPrivacyNote: string;
  draftLanguageLabel: string;
  generatingDraft: string;
  copyText: string;
  copied: string;
  downloadTxt: string;
  copyError: string;
  complaintFailed: string;
  whereHeading: string;
  whereBilling: string;
  whereNppa: string;
  whereExpired: string;
  whereConsumer: string;
  whereCommission: string;
  whereVerifyNote: string;
  accuracyLink: string;
  accuracyTitle: string;
  accuracyIntro: string;
  accuracyUpdated: string;
  accuracyBack: string;
  accuracyBillsTested: string;
  accuracyFalseAlarms: string;
  accuracyPrecision: string;
  accuracyRecall: string;
  accuracyReadHeading: string;
  accuracyQualityClean: string;
  accuracyQualityPhone: string;
  accuracyQualityPoor: string;
  accuracyOverall: string;
  accuracyFlagsHeading: string;
  accuracyCheckCol: string;
  accuracyLimitsHeading: string;
  accuracyLimit1: string;
  accuracyLimit2: string;
  accuracyLimit3: string;
  listenSummary: string;
  listenStop: string;
  listenNoVoice: string;
  toneLabel: string;
  tonePolite: string;
  toneFirm: string;
  toneHelp: string;
  explainToggle: string;
  explainAboveMrp: string;
  explainAboveMrpTodo: string;
  explainCeilingPrice: string;
  explainCeilingPriceReview: string;
  explainCeilingTodo: string;
  explainArithmetic: string;
  explainArithmeticTodo: string;
  explainDuplicate: string;
  explainDuplicateTodo: string;
  explainGenericSaving: string;
  explainGenericTodo: string;
  explainExpiry: string;
  explainExpiryTodo: string;
  explainUnverified: string;
  explainUnverifiedTodo: string;
  explainWhatToDo: string;
  askHeading: string;
  askNote: string;
  askQWhy: string;
  askQRefund: string;
  askQUnchecked: string;
  askQSave: string;
  askQNext: string;
  askQPrivacy: string;
  askNoneFlagged: string;
  askRefundLead: string;
  askRefundNote: string;
  askNoRefund: string;
  askNoneUnchecked: string;
  askSaveLead: string;
  askSaveNote: string;
  askNoSaving: string;
  askNextBody: string;
  askPrivacyBody: string;

  // Expired / 404 screen
  expiredTitle: string;
  expiredSubtitle: string;
  expiredHeading: string;
  expiredDefaultMessage: string;
  expiredBody: string;
  checkNewBill: string;

  // Offline upload queue (Part 1)
  offlineSavedMessage: string;
  offlineRemoveButton: string;
  offlineReplaceConfirm: string;

  // Device history (Part 2)
  recentBillsHeading: string;
  clearHistoryButton: string;
  expiresInHours: string;
  billNumberPrefix: string;
}
