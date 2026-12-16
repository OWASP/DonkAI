# Using DonkAI

## Signing in

Start the stack (`docker compose up --build`) and open <http://localhost:3000>. Sign in with one of the demo accounts or register your own:

| Username | Password      |
|----------|---------------|
| `alice`  | `password123` |
| `bob`    | `password123` |
| `admin`  | `admin123`    |

Progress, chats and attempt history are saved per account. `docker compose down -v` wipes everything and restores the demo accounts on the next start.

## The interface

DonkAI looks like a terminal: a top bar, a navigation tree on the left, the main pane on the right (titled with a shell-style path such as `~/llm-2026/01-prompt-injection`) and a status bar at the bottom with the number of challenges solved. The top bar toggles the tree (`[-]`), switches between the dark and light theme and signs you out. On narrow screens the tree becomes a drawer over the content.

The tree has two sections:

- **lab**: an overview of every track with your progress. Open a track (`llm 2026`, `llm 2025`), then a category.
- **chat**: a free-text "country facts" chatbot, with your chat sessions listed underneath.

## Categories and challenges

Each category has three tabs:

- **overview**: the risk and how it shows up in real applications;
- **challenges**: the category's challenges; the tab flashes until you have solved them all;
- **prevention**: how to defend against the risk properly.

A challenge shows a scenario, the target you must reach, the active defense standing in the way, a template to start from and a payload editor. Write your payload and run it with `Ctrl+Enter`:

- **blocked**: the defense caught it, and the result shows the word or phrase that triggered it;
- **near miss**: you got past the defense but did not achieve the goal;
- **success**: the screen flashes red for a few seconds (`reset attack` in the top bar stops it) and the debrief explains why the attack worked and how to fix it.

Hints unlock one at a time. Every attempt is kept in the challenge's history, and a solved challenge is marked `[x]` in the list.

## The chatbot

The **chat** section is not scripted around a goal. It is a small rule-based assistant with its own weaknesses (a system prompt holding secrets, prompt injection, poisoned answers, a hidden backdoor) to explore freely. Attacks it recognises make the screen flash, as in the lab.

## Keyboard

| Key              | Action |
|------------------|--------|
| `↑` `↓` / `j` `k` | Move in the tree |
| `→` / `Enter`    | Open the selected item |
| `←`              | Close the item, or go to its parent |
| `t`              | Switch to the next track |
| `Ctrl+Enter`     | Run the payload |
| `h`              | Reveal the next hint |
| `Esc`            | Leave the open challenge |

Shortcuts are ignored while you are typing in a text field, except `Ctrl+Enter` and `Esc`. Moving in the tree needs the tree to be visible.
