# Axi Quant E2E Test Plan

## Application Overview

Axi Quant is a self-hosted quantitative trading platform for A-stock/HK-stock/US-stock individual investors. The app features an AI Agent chat interface (SSE streaming), an Indicator Community marketplace, an Indicator IDE with code editing and AI generation, a Simulated Strategy trading system with position tracking and equity curves, user profile/credits management, billing/VIP plans, and system settings including LLM provider configuration. The frontend uses Vue 3 + TypeScript + Ant Design Vue 4 + Pinia with a dark fintech theme (gold primary #F59E0B). The backend is Flask 3 with DuckDB embedded database. The app is packaged as an Electron desktop shell.

## Test Scenarios

### 1. Authentication

**Seed:** `seed.spec.ts`

#### 1.1. Login with valid credentials

**File:** `tests/e2e/auth/login.spec.ts`

**Steps:**
  1. Navigate to http://localhost:8889
    - expect: Page redirects to /user/login (auth guard)
  2. Enter valid username in the username field
    - expect: Username field displays the entered value
  3. Enter valid password in the password field
    - expect: Password field shows masked characters
  4. Click the login submit button
    - expect: Loading spinner appears on button
    - expect: Success message toast is displayed
    - expect: Page navigates to /agent (Agent Chat page)
    - expect: Token is stored in localStorage

#### 1.2. Login with invalid credentials

**File:** `tests/e2e/auth/login-invalid.spec.ts`

**Steps:**
  1. Navigate to http://localhost:8889
    - expect: Page redirects to /user/login
  2. Enter invalid username
    - expect: Username field displays the entered value
  3. Enter invalid password
    - expect: Password field shows masked characters
  4. Click the login submit button
    - expect: Error message toast is displayed
    - expect: User remains on login page
    - expect: No token is stored in localStorage

#### 1.3. Login form validation - empty fields

**File:** `tests/e2e/auth/login-validation.spec.ts`

**Steps:**
  1. Navigate to login page
    - expect: Login form is displayed
  2. Click login button without filling any fields
    - expect: Validation error message appears below username field
    - expect: Validation error message appears below password field
  3. Enter username but leave password empty, click login
    - expect: Validation error appears below password field
  4. Enter password but leave username empty, click login
    - expect: Validation error appears below username field

#### 1.4. Logout from the application

**File:** `tests/e2e/auth/logout.spec.ts`

**Steps:**
  1. Login with valid credentials
    - expect: Page navigates to /agent
  2. Click the logout button in the header
    - expect: Token is removed from localStorage
    - expect: Page redirects to /user/login

#### 1.5. Auth guard redirects unauthenticated access

**File:** `tests/e2e/auth/guard-redirect.spec.ts`

**Steps:**
  1. Clear localStorage token
    - expect: No token in localStorage
  2. Navigate to http://localhost:8889/#/agent
    - expect: Page redirects to /user/login
  3. Navigate to http://localhost:8889/#/sim-strategy
    - expect: Page redirects to /user/login
  4. Navigate to http://localhost:8889/#/settings
    - expect: Page redirects to /user/login

#### 1.6. Authenticated user redirected from login to agent

**File:** `tests/e2e/auth/redirect-authenticated.spec.ts`

**Steps:**
  1. Set a valid token in localStorage
    - expect: Token is present
  2. Navigate to http://localhost:8889/#/user/login
    - expect: Page redirects to /agent (Agent Chat page)

### 2. Agent Chat

**Seed:** `seed.spec.ts`

#### 2.1. Agent chat page loads with session list and quick actions

**File:** `tests/e2e/agent/chat-load.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Page displays with sidebar (session list) on the left
    - expect: Main chat area is visible in the center
    - expect: Input bar is visible at the bottom
    - expect: Quick action cards are visible when no messages exist
    - expect: Page uses dark theme (background #0F172A, card #1E293B)

#### 2.2. Create new session

**File:** `tests/e2e/agent/new-session.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Session list sidebar is visible
  2. Click the 'New Session' button in the sidebar
    - expect: New session appears in the session list
    - expect: New session is highlighted as active
    - expect: Message area is cleared

#### 2.3. Send a message and receive SSE streaming response

**File:** `tests/e2e/agent/send-message.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Chat page is loaded
  2. Type a message in the input textarea
    - expect: Input textarea shows the typed text
    - expect: Send button becomes enabled
  3. Click the Send button
    - expect: User message appears in the message list
    - expect: Input textarea is cleared
    - expect: Send button becomes disabled (streaming state)
    - expect: Thinking indicator appears
    - expect: Assistant response streams in character by character
    - expect: Streaming completes and final response is displayed

#### 2.4. Send message with Enter key

**File:** `tests/e2e/agent/send-enter.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Chat page is loaded
  2. Type a message in the input textarea
    - expect: Input shows the typed text
  3. Press Enter key (without Shift)
    - expect: Message is sent
    - expect: User message appears in message list
    - expect: Input is cleared

#### 2.5. Shift+Enter inserts newline instead of sending

**File:** `tests/e2e/agent/shift-enter.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Chat page is loaded
  2. Type 'line1' in the input textarea
    - expect: Input shows 'line1'
  3. Press Shift+Enter
    - expect: Message is NOT sent
    - expect: A newline is inserted in the textarea
  4. Type 'line2' after the newline
    - expect: Input shows 'line1\nline2'

#### 2.6. Cannot send message while streaming

**File:** `tests/e2e/agent/disabled-during-streaming.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Chat page is loaded
  2. Send a message and wait for streaming to start
    - expect: Send button is disabled
    - expect: Input textarea is disabled
    - expect: Thinking indicator is visible

#### 2.7. Cannot send empty message

**File:** `tests/e2e/agent/empty-message.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Chat page is loaded
  2. Leave input textarea empty
    - expect: Send button is disabled
  3. Type only whitespace characters
    - expect: Send button remains disabled

#### 2.8. Switch between sessions

**File:** `tests/e2e/agent/switch-session.spec.ts`

**Steps:**
  1. Login and navigate to /agent, create two sessions and send messages in each
    - expect: Both sessions appear in sidebar
  2. Click on the second session in the sidebar
    - expect: Second session is highlighted as active
    - expect: Message list shows messages from the second session
  3. Click back on the first session
    - expect: First session is highlighted as active
    - expect: Message list shows messages from the first session

#### 2.9. Delete a session

**File:** `tests/e2e/agent/delete-session.spec.ts`

**Steps:**
  1. Login and navigate to /agent, create two sessions
    - expect: Both sessions appear in sidebar
  2. Click the delete button on the second session
    - expect: Second session is removed from sidebar
    - expect: If the deleted session was active, the first session becomes active

#### 2.10. Quick action sends predefined prompt

**File:** `tests/e2e/agent/quick-actions.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Quick action cards are visible
  2. Click on the 'Industry Research' quick action card
    - expect: The predefined prompt for industry research is sent
    - expect: User message with the preset prompt appears in the chat
    - expect: Agent begins streaming a response
  3. Click on the 'Stock Screening' quick action card
    - expect: The predefined prompt for stock screening is sent

#### 2.11. Agent thinking indicator displays during streaming

**File:** `tests/e2e/agent/thinking-indicator.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Chat page is loaded
  2. Send a message
    - expect: Thinking indicator appears after user message
    - expect: Thinking indicator disappears when streaming completes

#### 2.12. Agent message renders Markdown content

**File:** `tests/e2e/agent/markdown-rendering.spec.ts`

**Steps:**
  1. Login and navigate to /agent, send a message that returns formatted response
    - expect: Agent response renders Markdown formatting (headings, bold, lists)
    - expect: Code blocks are displayed with syntax highlighting if applicable
    - expect: Tables in the response are rendered properly

### 3. Indicator Community

**Seed:** `seed.spec.ts`

#### 3.1. Indicator community page loads with browse and purchases tabs

**File:** `tests/e2e/indicator/community-load.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-community
    - expect: Page displays with tabs: 'Browse' and 'My Purchases'
    - expect: Browse tab is active by default
    - expect: Search input, pricing type filter, and sort dropdown are visible
    - expect: Indicator cards are displayed in a grid layout
    - expect: Pagination is visible if there are more than 12 indicators

#### 3.2. Search indicators by keyword

**File:** `tests/e2e/indicator/search.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-community
    - expect: Browse tab is visible with search input
  2. Type a keyword in the search input
    - expect: Indicator list filters to matching results
    - expect: Non-matching indicators are hidden
  3. Clear the search input using the clear button
    - expect: All indicators are displayed again

#### 3.3. Filter indicators by pricing type

**File:** `tests/e2e/indicator/filter-pricing.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-community
    - expect: Pricing type dropdown is visible
  2. Select 'Free' from the pricing type dropdown
    - expect: Only free indicators are displayed
  3. Select 'Paid' from the pricing type dropdown
    - expect: Only paid indicators are displayed
  4. Select 'All' from the pricing type dropdown
    - expect: All indicators are displayed again

#### 3.4. Sort indicators

**File:** `tests/e2e/indicator/sort.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-community
    - expect: Sort dropdown is visible
  2. Select 'Score' sort option
    - expect: Indicators are sorted by score descending
  3. Select 'Newest' sort option
    - expect: Indicators are sorted by newest first
  4. Select 'Price Ascending' sort option
    - expect: Indicators are sorted by price low to high

### 4. Indicator Detail

**Seed:** `seed.spec.ts`

#### 4.1. Indicator detail page loads with full information

**File:** `tests/e2e/indicator/detail-load.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-community, click on an indicator card
    - expect: Detail page opens with indicator name as page title
    - expect: Pricing type tag is displayed (Free/VIP Free/Paid)
    - expect: Metadata is shown: view count, purchase count, rating with stars
    - expect: Indicator description is visible
    - expect: Code preview section is visible (collapsed by default)
    - expect: Purchase section with buy button is visible
    - expect: Comments section is visible

#### 4.2. Expand and collapse code preview

**File:** `tests/e2e/indicator/code-preview.spec.ts`

**Steps:**
  1. Navigate to an indicator detail page
    - expect: Code preview section shows a hint to expand
  2. Click the expand/detail button on code preview section
    - expect: Code block is displayed with full indicator code
    - expect: Button text changes to 'Collapse'
  3. Click the button again
    - expect: Code block is hidden
    - expect: Hint text is shown again

#### 4.3. Purchase a free indicator

**File:** `tests/e2e/indicator/purchase-free.spec.ts`

**Steps:**
  1. Navigate to a free indicator detail page
    - expect: Purchase button is visible and enabled
  2. Click the Purchase button
    - expect: Loading state appears on button
    - expect: Success message is displayed
    - expect: Purchase button is replaced with 'Purchased' tag
    - expect: Indicator appears in My Purchases tab

#### 4.4. View purchased indicators

**File:** `tests/e2e/indicator/my-purchases.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-community
    - expect: Browse tab is active
  2. Click on 'My Purchases' tab
    - expect: Table of purchased indicators is displayed
    - expect: Columns include: indicator name, price, purchase date
    - expect: Clicking an indicator name navigates to its detail page
    - expect: Empty state message shown if no purchases

### 5. Indicator IDE

**Seed:** `seed.spec.ts`

#### 5.1. Indicator IDE page loads with sidebar and editor area

**File:** `tests/e2e/indicator/ide-load.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-ide
    - expect: Sidebar with indicator list is visible on the left
    - expect: Main editor area is visible on the right
    - expect: 'New Indicator' button is visible in sidebar header
    - expect: If no indicators exist, empty state is shown in sidebar

### 6. Indicator IDE - create new indicator

**Seed:** `seed.spec.ts`

#### 6.1. Create a new indicator from scratch

**File:** `tests/e2e/indicator/ide-create.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-ide
    - expect: IDE page is loaded
  2. Click 'New Indicator' button
    - expect: Code editor area becomes active with empty code field
    - expect: Indicator name input field is editable
    - expect: Save, Verify, AI Generate, and Delete buttons are visible
  3. Enter an indicator name
    - expect: Name is displayed in the name input field
  4. Enter valid Python indicator code in the code editor
    - expect: Code is displayed in the code textarea
  5. Click the Save button
    - expect: Loading spinner appears on save button
    - expect: Success message is displayed
    - expect: New indicator appears in the sidebar list

#### 6.2. Verify indicator code

**File:** `tests/e2e/indicator/ide-verify.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-ide, select or create an indicator
    - expect: Code editor is visible with indicator code
  2. Enter valid indicator code
    - expect: Code is entered
  3. Click the Verify button
    - expect: Loading spinner appears on verify button
    - expect: Verify result panel appears below the editor
    - expect: Result shows success/failure status and any error messages
  4. Enter invalid indicator code and verify
    - expect: Verify result shows error details

### 7. Indicator IDE - AI generation

**Seed:** `seed.spec.ts`

#### 7.1. AI generate indicator from prompt

**File:** `tests/e2e/indicator/ide-ai-generate.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-ide, create or select an indicator
    - expect: Code editor is visible
  2. Click the 'AI Generate' button
    - expect: AI generation modal dialog opens
    - expect: Textarea for prompt input is visible
    - expect: Confirm and Cancel buttons are visible
  3. Enter a description prompt in the textarea
    - expect: Prompt text is visible in textarea
  4. Click the confirm/OK button
    - expect: Loading state appears on modal
    - expect: Generated code, name, and description are returned
    - expect: Code editor is populated with generated code
    - expect: Modal closes

### 8. Indicator IDE - delete indicator

**Seed:** `seed.spec.ts`

#### 8.1. Delete an existing indicator

**File:** `tests/e2e/indicator/ide-delete.spec.ts`

**Steps:**
  1. Login and navigate to /indicator-ide, select an indicator
    - expect: Indicator is loaded in the editor
    - expect: Delete button is visible (only for existing indicators)
  2. Click the Delete button
    - expect: Confirmation dialog appears
    - expect: Upon confirming, indicator is removed from sidebar
    - expect: Editor area returns to empty state

### 9. Sim Strategy List

**Seed:** `seed.spec.ts`

#### 9.1. Sim strategy list page loads with table

**File:** `tests/e2e/sim-strategy/list-load.spec.ts`

**Steps:**
  1. Login and navigate to /sim-strategy
    - expect: Page displays with 'Sim Strategy Management' title
    - expect: 'Create Sim Strategy' button is visible in card header
    - expect: Strategy table is visible with columns: name, status, actions
    - expect: Pagination is configured with 10 items per page
    - expect: Empty state shown if no strategies exist

### 10. Sim Strategy - create

**Seed:** `seed.spec.ts`

#### 10.1. Create a sim strategy with valid form data

**File:** `tests/e2e/sim-strategy/create.spec.ts`

**Steps:**
  1. Login and navigate to /sim-strategy, click 'Create Sim Strategy'
    - expect: Create form page is displayed
  2. Enter strategy name in the name field
    - expect: Name is visible
  3. Enter strategy code in the code textarea
    - expect: Code is visible in textarea
  4. Select exchange from dropdown (A 股 / 港股 / 美股)
    - expect: Selected exchange is displayed
  5. Select timeframe from dropdown (1min / 5min / 15min / 1h / 1d)
    - expect: Selected timeframe is displayed
  6. Enter initial capital (default 100000)
    - expect: Capital value is displayed with comma formatting
  7. Click the Create button
    - expect: Loading state appears
    - expect: Success message is displayed
    - expect: Page navigates to the new strategy detail page

### 11. Sim Strategy - form validation

**Seed:** `seed.spec.ts`

#### 11.1. Create form validates required fields

**File:** `tests/e2e/sim-strategy/create-validation.spec.ts`

**Steps:**
  1. Navigate to create sim strategy page
    - expect: Form is displayed
  2. Click Create without filling any fields
    - expect: Validation error on strategy name field
    - expect: Validation error on strategy code field
  3. Fill only the name, click Create
    - expect: Validation error on code field

### 12. Sim Strategy - detail view

**Seed:** `seed.spec.ts`

#### 12.1. Strategy detail page displays all information

**File:** `tests/e2e/sim-strategy/detail.spec.ts`

**Steps:**
  1. Login and navigate to an existing strategy detail page
    - expect: Strategy name is displayed as card title
    - expect: Status badge shows running/stopped
    - expect: Descriptions section shows: name, status, code
    - expect: Stats row shows: cumulative return %, max drawdown %, Sharpe ratio, total trades
    - expect: Profit/loss values use CSS variable colors (green for profit, red for loss)
    - expect: Equity curve chart (SimPositionChart) is displayed
    - expect: Start/Stop button is visible based on current status
    - expect: Back button is visible

#### 12.2. Start a stopped strategy

**File:** `tests/e2e/sim-strategy/start.spec.ts`

**Steps:**
  1. Navigate to a stopped strategy detail page
    - expect: Start button is visible and enabled
  2. Click the Start button
    - expect: Loading state appears
    - expect: Success message is displayed
    - expect: Status badge changes to 'running'
    - expect: Start button changes to Stop button

#### 12.3. Stop a running strategy

**File:** `tests/e2e/sim-strategy/stop.spec.ts`

**Steps:**
  1. Navigate to a running strategy detail page
    - expect: Stop button is visible and enabled
  2. Click the Stop button
    - expect: Loading state appears
    - expect: Success message is displayed
    - expect: Status badge changes to 'stopped'
    - expect: Stop button changes to Start button

### 13. Sim Strategy - lifecycle from list

**Seed:** `seed.spec.ts`

#### 13.1. Start/stop/delete strategies from list page

**File:** `tests/e2e/sim-strategy/lifecycle.spec.ts`

**Steps:**
  1. Login and navigate to /sim-strategy with existing strategies
    - expect: Strategy list is displayed
  2. Click Start on a stopped strategy
    - expect: Success message is displayed
    - expect: Strategy status updates to 'running'
    - expect: Start button changes to Stop button
  3. Click Stop on a running strategy
    - expect: Success message is displayed
    - expect: Strategy status updates to 'stopped'
  4. Click Delete on a strategy and confirm
    - expect: Confirmation dialog appears
    - expect: After confirm, strategy is removed from the list

#### 13.2. Click strategy name navigates to detail

**File:** `tests/e2e/sim-strategy/navigate-detail.spec.ts`

**Steps:**
  1. Login and navigate to /sim-strategy
    - expect: Strategy list is visible
  2. Click on a strategy name link
    - expect: Page navigates to /sim-strategy/{id}
    - expect: Strategy detail page is displayed

### 14. Sim Strategy - position chart

**Seed:** `seed.spec.ts`

#### 14.1. Position chart renders on strategy detail

**File:** `tests/e2e/sim-strategy/position-chart.spec.ts`

**Steps:**
  1. Login and navigate to a strategy with trading history
    - expect: SimPositionChart component is visible
    - expect: ECharts equity curve is rendered in dark theme
    - expect: Chart displays time axis and equity value axis
    - expect: Chart uses gold primary color for the series line

### 15. Settings - LLM Configuration

**Seed:** `seed.spec.ts`

#### 15.1. LLM config page loads with provider selection

**File:** `tests/e2e/settings/llm-config-load.spec.ts`

**Steps:**
  1. Login and navigate to /settings
    - expect: Settings page displays with tabs: 'LLM Config' and 'Notification Config'
    - expect: LLM Config tab is active by default

#### 15.2. Configure LLM provider

**File:** `tests/e2e/settings/llm-config-save.spec.ts`

**Steps:**
  1. Login and navigate to /settings, LLM Config tab
    - expect: Provider dropdown shows: OpenAI, DeepSeek, Qwen, Ollama
  2. Select a provider from dropdown
    - expect: Selected provider is displayed
  3. Enter an API key
    - expect: API key is masked by default
    - expect: Show/Hide toggle button is visible
  4. Toggle to show API key
    - expect: API key is displayed in plain text
  5. Toggle to hide API key
    - expect: API key is masked again
  6. Enter a custom base URL
    - expect: Base URL is visible in input
  7. Select or type a model name
    - expect: Model dropdown supports search filtering
    - expect: Custom model can be added via input at bottom of dropdown
  8. Click Save button
    - expect: Loading state appears
    - expect: Success message is displayed
    - expect: Settings are persisted

### 16. Settings - Notification Configuration

**Seed:** `seed.spec.ts`

#### 16.1. Notification config page loads with webhook options

**File:** `tests/e2e/settings/notification-config.spec.ts`

**Steps:**
  1. Login and navigate to /settings
    - expect: Settings page is visible
  2. Click on 'Notification Config' tab
    - expect: Notification configuration form is displayed
    - expect: Webhook options for WeChat Work, Feishu, DingTalk are visible
    - expect: Test notification button is available

### 17. Profile Management

**Seed:** `seed.spec.ts`

#### 17.1. Profile page loads with info, password, and credits tabs

**File:** `tests/e2e/profile/profile-load.spec.ts`

**Steps:**
  1. Login and navigate to /profile
    - expect: Profile page displays with tabs: Profile Info, Change Password, Credits Log
    - expect: Profile Info tab is active by default
    - expect: User information is displayed (username, email, role)

### 18. Profile - Change Password

**Seed:** `seed.spec.ts`

#### 18.1. Change password with valid input

**File:** `tests/e2e/profile/change-password.spec.ts`

**Steps:**
  1. Login and navigate to /profile
    - expect: Profile page is visible
  2. Click on 'Change Password' tab
    - expect: Password change form is displayed with old password, new password, confirm password fields
  3. Enter current password, new password, and confirm new password
    - expect: All fields are filled
  4. Click submit button
    - expect: Loading state appears
    - expect: Success message is displayed

### 19. Profile - Credits Log

**Seed:** `seed.spec.ts`

#### 19.1. Credits log displays transaction history

**File:** `tests/e2e/profile/credits-log.spec.ts`

**Steps:**
  1. Login and navigate to /profile
    - expect: Profile page is visible
  2. Click on 'Credits Log' tab
    - expect: Credits log table is displayed
    - expect: Transactions show: type, amount, balance after, timestamp
    - expect: Pagination is available for long history

### 20. Billing

**Seed:** `seed.spec.ts`

#### 20.1. Billing page loads with status and plans

**File:** `tests/e2e/billing/billing-load.spec.ts`

**Steps:**
  1. Login and navigate to /billing
    - expect: Billing status card shows: credits balance, VIP status, VIP expiry date
    - expect: Info alert about admin activation is displayed
    - expect: Available plans are displayed in a grid
    - expect: Each plan card shows: name, price, credits grant, description, features

### 21. Navigation and Layout

**Seed:** `seed.spec.ts`

#### 21.1. Basic layout renders with sidebar navigation

**File:** `tests/e2e/layout/sidebar-navigation.spec.ts`

**Steps:**
  1. Login to the application
    - expect: BasicLayout is rendered with dark sidebar
    - expect: Logo shows 'Axi Quant' (or 'AQ' when collapsed)
    - expect: Menu items visible: Agent, Sim Strategy, Indicator Community, Indicator IDE, Settings, Billing, Profile
    - expect: Header shows current page title and logout button
    - expect: Content area displays the current page

#### 21.2. Sidebar collapse and expand

**File:** `tests/e2e/layout/sidebar-collapse.spec.ts`

**Steps:**
  1. Login to the application
    - expect: Sidebar is expanded with full text labels
  2. Click the collapse toggle button in sidebar
    - expect: Sidebar collapses to icon-only mode
    - expect: Logo changes from 'Axi Quant' to 'AQ'
    - expect: Content area expands to fill the freed space

#### 21.3. Navigate to all pages via sidebar menu

**File:** `tests/e2e/layout/navigate-all-pages.spec.ts`

**Steps:**
  1. Login to the application
    - expect: BasicLayout is visible
  2. Click 'Agent' menu item
    - expect: Page navigates to /agent
    - expect: Agent chat page is displayed
    - expect: Sidebar highlights 'Agent'
  3. Click 'Sim Strategy' menu item
    - expect: Page navigates to /sim-strategy
    - expect: Sim strategy list is displayed
  4. Click 'Indicator Community' menu item
    - expect: Page navigates to /indicator-community
    - expect: Indicator community page is displayed
  5. Click 'Indicator IDE' menu item
    - expect: Page navigates to /indicator-ide
    - expect: IDE page is displayed
  6. Click 'Settings' menu item
    - expect: Page navigates to /settings
    - expect: Settings page is displayed
  7. Click 'Billing' menu item
    - expect: Page navigates to /billing
    - expect: Billing page is displayed
  8. Click 'Profile' menu item
    - expect: Page navigates to /profile
    - expect: Profile page is displayed

### 22. Cross-Cutting Concerns

**Seed:** `seed.spec.ts`

#### 22.1. Dark theme is applied consistently across all pages

**File:** `tests/e2e/theme/dark-theme.spec.ts`

**Steps:**
  1. Login and visit each page: /agent, /sim-strategy, /indicator-community, /indicator-ide, /settings, /billing, /profile
    - expect: Background uses var(--color-background) (#0F172A)
    - expect: Cards use var(--color-card) (#1E293B)
    - expect: Text uses var(--color-foreground) (#F8FAFC)
    - expect: Primary buttons use gold color (#F59E0B)
    - expect: Profit values are green (#22C55E)
    - expect: Loss values are red (#EF4444)
    - expect: Border radius is 8px on cards and inputs

#### 22.2. Error handling displays user-friendly messages

**File:** `tests/e2e/error/error-handling.spec.ts`

**Steps:**
  1. Trigger API errors on various pages (login with wrong creds, save with invalid data, etc.)
    - expect: Error message toast is displayed
    - expect: User is not shown raw stack traces
    - expect: Loading states are properly cleared on error
    - expect: Form inputs retain user-entered values after error

#### 22.3. Loading states are visible during async operations

**File:** `tests/e2e/loading/loading-states.spec.ts`

**Steps:**
  1. Login (observe loading on login button)
    - expect: Login button shows loading spinner
  2. Navigate to sim strategy list
    - expect: Table shows loading state during fetch
  3. Navigate to indicator community
    - expect: Spin overlay shows during data load
  4. Save LLM config
    - expect: Save button shows loading state

#### 22.4. 404 page for unknown routes

**File:** `tests/e2e/error/404.spec.ts`

**Steps:**
  1. Login and navigate to /nonexistent-route
    - expect: 404 Not Found page is displayed
    - expect: Option to navigate back to home is available

#### 22.5. Responsive layout handles window resize

**File:** `tests/e2e/layout/responsive.spec.ts`

**Steps:**
  1. Login and navigate to /agent
    - expect: Layout renders correctly at default viewport (1280x720)
  2. Resize browser window to narrow width (768px)
    - expect: Sidebar collapses or hides gracefully
    - expect: Content area adjusts to available width
    - expect: No horizontal scrollbar appears
  3. Resize browser window to wide width (1920px)
    - expect: Layout uses available space properly
    - expect: Content remains readable
