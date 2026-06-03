# AI Assistant Test Plan

## Application Overview

The AI Assistant is a chat-based interface at the /agent route. It features a two-panel layout with a session list sidebar on the left and a chat area on the right. Users can create, switch, and delete sessions; send messages via text input or quick action cards; and receive streaming AI responses rendered as markdown. The backend uses SSE (Server-Sent Events) for streaming responses, and the frontend uses a Vue 3 composable pattern for state management.

## Test Scenarios

### 1. Session Management

**Seed:** `AxiQuant-Vue3/tests/agent/seed.spec.ts`

#### 1.1. Create New Session

**File:** `AxiQuant-Vue3/tests/agent/session-management.spec.ts`

**Steps:**
  1. Navigate to /agent route
    - expect: Page loads with AI Assistant interface visible
    - expect: Session list sidebar displays existing sessions
    - expect: Chat area shows quick action cards (no messages in current session)
  2. Click the '新建会话' (New Session) button in the session list header
    - expect: A new session is created and added to the session list
    - expect: The new session becomes the active session (highlighted)
    - expect: Chat area switches to show quick action cards again (empty session)
    - expect: Input textarea is enabled and ready for input
  3. Verify the new session appears at the top of the session list with title '新建会话'
    - expect: New session item is visible with title '新建会话'
    - expect: Session has no timestamp or shows '刚刚' (just now)
    - expect: New session is highlighted with active styling (border + background)

#### 1.2. Switch Between Sessions

**File:** `AxiQuant-Vue3/tests/agent/session-management.spec.ts`

**Steps:**
  1. Create a new session by clicking '新建会话' button
    - expect: New session is created and becomes active
  2. Type a message in the input box and send it by pressing Enter
    - expect: User message appears in chat area
    - expect: Message is displayed on the right side with 'U' avatar
    - expect: Input box is cleared after sending
  3. Click on a different session item in the session list
    - expect: The clicked session becomes active (highlighted)
    - expect: Chat area switches to show the new session's message history
    - expect: If the session has messages, they are displayed
    - expect: If the session is empty, quick action cards are shown
  4. Click back to the original session
    - expect: Original session becomes active again
    - expect: Previous message history is restored and visible
    - expect: User message from earlier is still displayed

#### 1.3. Delete a Session

**File:** `AxiQuant-Vue3/tests/agent/session-management.spec.ts`

**Steps:**
  1. Hover over a session item in the session list
    - expect: Delete button (trash icon) becomes visible on the session item
    - expect: Delete button appears on the right side of the session item
  2. Click the delete button on a non-active session
    - expect: The session is removed from the session list
    - expect: Chat area remains on the current active session
    - expect: Remaining sessions reflow to fill the gap
  3. Click the delete button on the currently active session
    - expect: The session is removed from the list
    - expect: Another session becomes active (first in list or empty state)
    - expect: Chat area updates to show the new active session's content
    - expect: Input box is cleared
  4. Delete all sessions until the list is empty
    - expect: Session list shows empty state with '暂无会话' message
    - expect: Chat area shows quick action cards
    - expect: Input box can still be used to start a new conversation

#### 1.4. Session List Scrolling

**File:** `AxiQuant-Vue3/tests/agent/session-management.spec.ts`

**Steps:**
  1. Create multiple sessions (20+) to overflow the session list container
    - expect: Session list becomes scrollable
    - expect: Scrollbar appears on the session list container
    - expect: Session list has max-height: 100vh constraint
  2. Scroll the session list up and down
    - expect: All session items are accessible via scrolling
    - expect: Scrolling is smooth and confined to the session list area
    - expect: Main chat area remains visible and stationary during sidebar scroll
  3. Verify the session list container CSS properties
    - expect: Container has max-height: 100vh
    - expect: Container has overflow-y: auto
    - expect: Session items are properly aligned and spaced

### 2. Chat Functionality

**Seed:** `AxiQuant-Vue3/tests/agent/seed.spec.ts`

#### 2.1. Send Message via Input Bar

**File:** `AxiQuant-Vue3/tests/agent/chat-functionality.spec.ts`

**Steps:**
  1. Navigate to /agent and select an active session
    - expect: Chat area shows either quick actions (empty) or message history
  2. Click on the input textarea and type 'Hello, this is a test message'
    - expect: Text appears in the textarea
    - expect: Send button becomes enabled (not disabled)
    - expect: Textarea auto-sizes to fit content (min 1 row, max 6 rows)
  3. Click the Send button
    - expect: User message appears in the chat area
    - expect: Message is displayed on the right side with 'U' avatar on the right
    - expect: Input textarea is cleared
    - expect: Send button becomes disabled again
  4. Type another message and press Enter key
    - expect: Message is sent successfully
    - expect: New message appears in chat area
    - expect: Input textarea is cleared
    - expect: Chat scrolls to bottom to show latest message
  5. Press Shift+Enter while typing
    - expect: A new line is inserted in the textarea
    - expect: Message is NOT sent
    - expect: Textarea expands to show the new line

#### 2.2. Streaming Response Display

**File:** `AxiQuant-Vue3/tests/agent/chat-functionality.spec.ts`

**Steps:**
  1. Send a message to trigger an AI response
    - expect: AI avatar appears on the left side of the chat area
    - expect: Thinking indicator (spinner + '思考中' text) appears if no content yet
    - expect: Message area is ready to receive streaming content
  2. Wait for the SSE response to start streaming
    - expect: AI message content begins appearing character by character
    - expect: Thinking indicator disappears once content starts flowing
    - expect: Chat auto-scrolls to keep the latest content visible
  3. Monitor the streaming until completion
    - expect: Content is rendered as markdown (headings, lists, code blocks)
    - expect: Thinking indicator is no longer visible
    - expect: Send button becomes enabled again
    - expect: Input textarea becomes enabled
  4. Verify the SSE network request
    - expect: POST request is sent to /api/agent/chat
    - expect: Request body contains session_id and message fields
    - expect: Response content-type is 'text/event-stream'
    - expect: Response status is 200

#### 2.3. Input Bar Disabled State

**File:** `AxiQuant-Vue3/tests/agent/chat-functionality.spec.ts`

**Steps:**
  1. Send a message to start streaming response
    - expect: Input textarea becomes disabled (cannot type)
    - expect: Send button becomes disabled
    - expect: User cannot send another message while streaming
  2. Wait for streaming to complete
    - expect: Input textarea becomes enabled again
    - expect: Send button becomes enabled (if text is entered)
    - expect: User can type and send new messages

### 3. Message Display

**Seed:** `AxiQuant-Vue3/tests/agent/seed.spec.ts`

#### 3.1. User Message Alignment (Right Side)

**File:** `AxiQuant-Vue3/tests/agent/message-display.spec.ts`

**Steps:**
  1. Send a user message in an active session
    - expect: User message bubble appears on the right side of the chat area
    - expect: User avatar ('U') appears on the far right, next to the message
    - expect: Message has flex-direction: row-reverse applied
    - expect: Message background uses var(--color-active) styling
    - expect: Message has rounded corners with specific pattern (12px 12px 4px 12px)
  2. Verify CSS classes on user message element
    - expect: Element has class 'message-item--user'
    - expect: Element has class 'message-item'
    - expect: Element has style flex-direction: row-reverse

#### 3.2. AI Message Alignment (Left Side)

**File:** `AxiQuant-Vue3/tests/agent/message-display.spec.ts`

**Steps:**
  1. Wait for AI response to complete
    - expect: AI message appears on the left side of the chat area
    - expect: AI avatar ('AI') appears on the far left, before the message
    - expect: Message has flex-direction: row applied (default)
    - expect: Content is rendered through MarkdownRenderer component
  2. Verify CSS classes on AI message element
    - expect: Element has class 'message-item--assistant'
    - expect: Element has class 'message-item'
    - expect: Element has default flex-direction (row)

#### 3.3. Avatar Positioning

**File:** `AxiQuant-Vue3/tests/agent/message-display.spec.ts`

**Steps:**
  1. Send a message and wait for response
    - expect: User avatar ('U') is on the right side of the user message
    - expect: AI avatar ('AI') is on the left side of the AI message
    - expect: Avatars are 32x32 pixels with 6px border radius
    - expect: User avatar has var(--color-hover) background
    - expect: AI avatar has var(--color-primary) background
    - expect: Avatar text is centered vertically and horizontally
  2. Verify avatar content
    - expect: User avatar displays 'U' letter
    - expect: AI avatar displays 'AI' text

#### 3.4. Message Bubble Styling

**File:** `AxiQuant-Vue3/tests/agent/message-display.spec.ts`

**Steps:**
  1. Send messages and verify bubble appearance
    - expect: User messages have background color var(--color-active)
    - expect: User messages have padding 10px 14px
    - expect: User messages have border-radius 12px 12px 4px 12px (tail pointing right)
    - expect: AI messages have no special background (transparent)
    - expect: AI messages have padding 2px 0
    - expect: Message content max-width is 85% of container

### 4. Quick Actions

**Seed:** `AxiQuant-Vue3/tests/agent/seed.spec.ts`

#### 4.1. Quick Actions Display and Interaction

**File:** `AxiQuant-Vue3/tests/agent/quick-actions.spec.ts`

**Steps:**
  1. Navigate to /agent or create a new session
    - expect: Quick action cards are displayed in the chat area
    - expect: 6 quick action cards are visible in a 3-column grid
    - expect: Cards include: 行业研究, 股票筛选, 个股分析, 财报分析, 指标生成, 交易复盘
  2. Hover over a quick action card
    - expect: Card border color changes to var(--color-primary)
    - expect: Card has a subtle shadow effect
    - expect: Card shifts up slightly (translateY -2px)
  3. Click on the '行业研究' (Industry Research) card
    - expect: The prompt text is sent as a message
    - expect: User message appears in chat area with the prompt
    - expect: AI response begins streaming
    - expect: Quick action cards disappear (replaced by messages)
  4. Create a new session after using quick actions
    - expect: Quick action cards reappear in the new empty session
    - expect: All 6 cards are displayed again

#### 4.2. Quick Actions Grid Layout

**File:** `AxiQuant-Vue3/tests/agent/quick-actions.spec.ts`

**Steps:**
  1. Verify quick actions grid layout
    - expect: Grid has 3 columns (grid-template-columns: repeat(3, 1fr))
    - expect: Gap between cards is 16px
    - expect: Max width is 600px
    - expect: Cards are centered in the chat area
  2. Verify card content structure
    - expect: Each card has an icon at the top
    - expect: Each card has a label below the icon
    - expect: Each card has a description below the label
    - expect: Text is centered within each card

### 5. Error Handling

**Seed:** `AxiQuant-Vue3/tests/agent/seed.spec.ts`

#### 5.1. Network Error Display

**File:** `AxiQuant-Vue3/tests/agent/error-handling.spec.ts`

**Steps:**
  1. Simulate network failure by blocking API requests
    - expect: User message appears normally in chat
    - expect: AI message placeholder shows 'Error: [error message]'
    - expect: Error message includes the HTTP status code if available
    - expect: Streaming state is reset
    - expect: Input box becomes enabled again

#### 5.2. 404 Session Not Found

**File:** `AxiQuant-Vue3/tests/agent/error-handling.spec.ts`

**Steps:**
  1. Navigate to a non-existent session ID (if possible via URL manipulation)
    - expect: Appropriate error message is displayed
    - expect: App does not crash
    - expect: User can navigate to other valid sessions

### 6. Markdown Rendering

**Seed:** `AxiQuant-Vue3/tests/agent/seed.spec.ts`

#### 6.1. AI Response Markdown Rendering

**File:** `AxiQuant-Vue3/tests/agent/markdown-rendering.spec.ts`

**Steps:**
  1. Send a message that triggers a markdown-formatted AI response
    - expect: Headings are rendered with proper size and weight (h1: 20px, h2: 18px, h3: 16px)
    - expect: Paragraphs have 8px vertical margin
    - expect: Lists (ul/ol) have left padding of 24px
    - expect: Blockquotes have a left border using var(--color-primary)
    - expect: Links are styled with var(--color-primary) color
  2. Verify code rendering
    - expect: Inline code has background var(--color-muted) with padding
    - expect: Code blocks have dark background (#1e1e1e) with syntax highlighting
    - expect: Code blocks have 16px padding and 6px border radius
    - expect: Code uses monospace font family
  3. Verify table rendering
    - expect: Tables have collapsed borders
    - expect: Table headers have var(--color-muted) background
    - expect: Table cells have 8px 12px padding
  4. Verify special elements
    - expect: Horizontal rules render as 1px solid lines
    - expect: Images have max-width 100% with 4px border radius
    - expect: Word break is set to break-word for long content

### 7. Thinking Indicator

**Seed:** `AxiQuant-Vue3/tests/agent/seed.spec.ts`

#### 7.1. Streaming/Thinking Indicator Behavior

**File:** `AxiQuant-Vue3/tests/agent/thinking-indicator.spec.ts`

**Steps:**
  1. Send a message to trigger AI response
    - expect: Thinking indicator appears with spinning animation
    - expect: Indicator shows '思考中' (thinking) text
    - expect: Spinner is small size (a-spin size='small')
  2. Wait for response content to start streaming
    - expect: Thinking indicator disappears once content begins
    - expect: Content replaces the thinking indicator in place
  3. Verify thinking indicator styling
    - expect: Indicator has flex layout with 8px gap
    - expect: Text has pulse animation (opacity 0.6 to 1 over 1.5s)
    - expect: Text color is var(--color-muted-foreground)
    - expect: Text font size is 13px
  4. Verify thinking indicator only shows when appropriate
    - expect: Indicator only shows when isStreaming is true AND content is empty
    - expect: Indicator does not show once content has started flowing
    - expect: Indicator is only shown for assistant messages, not user messages
