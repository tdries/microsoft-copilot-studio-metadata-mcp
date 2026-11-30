# YAML shapes seen in `botcomponent.data`

Generated from a real environment (21 agents, 322 components, November 2026). Keys and enumerated values only:
no names, texts or addresses. The number is how many components carried the key. Microsoft does not document
this YAML, so treat it as observed, not guaranteed. Use it when you extend `decode.py`.

## AdaptiveDialog (262 components)

```
 262  beginDialog.id
 102  beginDialog.intent
 101  beginDialog.intent.displayName
 100  beginDialog.intent.includeInOnSelectIntent
 102  beginDialog.intent.triggerQueries
 262  beginDialog.kind
  20  beginDialog.priority
  20  beginDialog.triggerBehavior
   1  inputType
 262  kind
   1  modelDescription
   1  outputType
 100  startBehavior
```

Enumerated values seen:

* `beginDialog.kind` = `OnConversationStart` (20)
* `beginDialog.kind` = `OnError` (20)
* `beginDialog.kind` = `OnEscalate` (20)
* `beginDialog.kind` = `OnRecognizedIntent` (82)
* `beginDialog.kind` = `OnSelectIntent` (20)
* `beginDialog.kind` = `OnSignIn` (20)
* `beginDialog.kind` = `OnSystemRedirect` (40)
* `beginDialog.kind` = `OnUnknownIntent` (40)
* `kind` = `AdaptiveDialog` (262)

## KnowledgeSourceConfiguration (24 components)

```
  24  kind
  24  source
  10  source.connectionProperties
  10  source.connectionProperties.mode
  24  source.kind
  14  source.site
  10  source.skillConfiguration
```

Enumerated values seen:

* `kind` = `KnowledgeSourceConfiguration` (24)
* `source.connectionProperties.mode` = `Invoker` (10)
* `source.kind` = `FederatedStructuredSearchSource` (10)
* `source.kind` = `SharePointSearchSource` (14)

## GptComponentMetadata (17 components)

```
   8  aISettings
   1  aISettings.extensionData
   1  aISettings.extensionData.lastUsedCustomModel
   8  aISettings.model
   6  aISettings.model.kind
   2  aISettings.model.modelNameHint
   9  conversationStarters
  50  conversationStarters[].text
  50  conversationStarters[].title
   9  displayName
  12  gptCapabilities
   1  gptCapabilities.codeInterpreter
   3  gptCapabilities.webBrowsing
  17  instructions
  17  kind
```

Enumerated values seen:

* `aISettings.model.kind` = `CurrentModels` (6)
* `kind` = `GptComponentMetadata` (17)

## TaskDialog (17 components)

```
  17  action
  15  action.connectionProperties
  15  action.connectionProperties.mode
   2  action.connectionProperties.usageDescription
  15  action.connectionReference
   2  action.flowId
  17  action.kind
   8  action.operationDetails
   8  action.operationDetails.kind
   8  action.operationDetails.operationId
   1  action.operationDetails.tools
   1  action.operationDetails.tools.kind
   7  action.operationId
   1  confirmation
   1  confirmation.activity
   1  confirmation.mode
   3  inputs
   3  inputs[].defaultValue
  19  inputs[].description
  20  inputs[].kind
  13  inputs[].name
  20  inputs[].propertyName
   3  inputs[].shouldPromptUser
   1  inputs[].value
  17  kind
  16  modelDescription
  17  modelDisplayName
   9  outputMode
   9  outputs
  12  outputs[].propertyName
```

Enumerated values seen:

* `action.connectionProperties.mode` = `Invoker` (11)
* `action.connectionProperties.mode` = `Maker` (4)
* `action.kind` = `InvokeConnectorTaskAction` (7)
* `action.kind` = `InvokeExternalAgentTaskAction` (8)
* `action.kind` = `InvokeFlowTaskAction` (2)
* `action.operationDetails.kind` = `ModelContextProtocolMetadata` (8)
* `action.operationDetails.tools.kind` = `UseAllTools` (1)
* `confirmation.mode` = `Strict` (1)
* `inputs[].kind` = `AutomaticTaskInput` (19)
* `inputs[].kind` = `ManualTaskInput` (1)
* `kind` = `TaskDialog` (17)

## DefaultFeedbackCollection (1 components)

```
   1  kind
```

Enumerated values seen:

* `kind` = `DefaultFeedbackCollection` (1)

## Step kinds inside topics

Counted over every `beginDialog.actions` tree, including `elseActions` and `conditions[].actions`.

| Step kind | Count |
|---|---|
| `SendActivity` | 302 |
| `ConditionGroup` | 200 |
| `Question` | 120 |
| `BeginDialog` | 80 |
| `CancelAllDialogs` | 60 |
| `SetVariable` | 42 |
| `CSATQuestion` | 20 |
| `EndConversation` | 20 |
| `OAuthInput` | 20 |
| `ClearAllVariables` | 20 |
| `SearchAndSummarizeContent` | 20 |
| `EndDialog` | 20 |
| `SetTextVariable` | 20 |
| `EditTable` | 20 |
| `ReplaceDialog` | 20 |
| `LogCustomTelemetryEvent` | 20 |

## JSON keys in `bot.configuration`

```
  21  $kind
  20  aISettings
  20  aISettings.$kind
   8  aISettings.contentModeration
  20  aISettings.isFileAnalysisEnabled
  20  aISettings.isSemanticSearchEnabled
  20  aISettings.optInUseLatestModels
  20  aISettings.useModelKnowledge
   1  agentSettings
   1  agentSettings.$kind
   1  agentSettings.instructions
   1  agentSettings.instructions.$kind
   1  agentSettings.model
   1  agentSettings.model.$kind
   1  agentSettings.model.series
   1  agentSettings.web
   1  agentSettings.web.$kind
   1  agentSettings.web.enableWebSearch
   1  categories
   4  channels
   1  deferredProvisioning
  17  gPTSettings
  17  gPTSettings.$kind
  17  gPTSettings.defaultSchemaName
   5  isAgentConnectable
   3  isLightweightBot
   2  publishOnCreate
   2  publishOnImport
  11  recognizer
  11  recognizer.$kind
  16  settings
  16  settings.GenerativeActionsEnabled
```

## JSON keys in `bot.applicationmanifestinformation`

```
  16  $kind
   9  copilotChat
   8  copilotChat.$kind
   7  copilotChat.isEnabled
  16  microsoft365
  15  microsoft365.$kind
   9  microsoft365.appId
   1  microsoft365.lastSharingUpdateDateTimeUtc
   1  microsoft365.lobAppId
   1  microsoft365.lobTitleId
   9  microsoft365.shareLink
  16  microsoft365.titleId
  12  teams
  11  teams.$kind
   3  teams.accentColor
   9  teams.botChannelRegistrationAppId
   3  teams.colorIcon
   3  teams.developerName
   1  teams.disclaimer
   2  teams.isPowerPlatformStoreDiscoverable
   1  teams.isTeamsIvrEnabled
   3  teams.longDescription
   3  teams.microsoftPartnerNetworkId
   3  teams.outlineIcon
   3  teams.privacyLink
   3  teams.scopes
   3  teams.shortDescription
   1  teams.singleSignOnAadApplicationClientId
   1  teams.singleSignOnResourceUri
   1  teams.supportsCalling
   3  teams.teamsCollaborationEnabled
   3  teams.teamsRaId
   3  teams.termsLink
  12  teams.version
   3  teams.websiteLink
```

## JSON keys in `bot.synchronizationstatus`

```
  20  $kind
  21  contentVersion
  21  currentSynchronizationState
  20  currentSynchronizationState.$kind
  20  currentSynchronizationState.botRegistration
  20  currentSynchronizationState.botRegistration.$kind
  20  currentSynchronizationState.botRegistration.applicationId
  20  currentSynchronizationState.botRegistration.botRegistrationIdConsumptionTime
  20  currentSynchronizationState.botRegistration.isAppAvailableInTenant
   4  currentSynchronizationState.channels
  21  currentSynchronizationState.provisioningStatus
  20  currentSynchronizationState.state
  21  lastFinishedPublishOperation
  13  lastFinishedPublishOperation.$kind
  13  lastFinishedPublishOperation.operationEnd
  13  lastFinishedPublishOperation.operationStart
  13  lastFinishedPublishOperation.status
   1  lastFinishedPublishOperation.userId
  13  lastPublishedDetails
  13  lastPublishedDetails.$kind
  13  lastPublishedDetails.authenticationMode
   4  lastPublishedOnUtc
   1  lastPublishedUserId
  20  lastSynchronizedOnUtc
```
