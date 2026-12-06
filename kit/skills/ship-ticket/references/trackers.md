# Trackers

The skill uses a tracker for six things: read a ticket with its labels, links and comments; find the next one; move it between states; assign it; comment on it; label it. The project profile says how this project does each. This file gives the usual way per tracker. Read only the section for yours.

The skill names five states: To Do, In Progress, In Review, Done and Rejected. The profile maps each to the tracker's own name, for example "Rejected" to "Won't Do" or to a closed issue with a label.

An MCP server's tool names change between versions. List the server's tools before the first call, and do not call a name from memory. A server that needs a sign-in (OAuth) cannot be authorized from a headless session: say so and stop instead of guessing.

## Jira

- Reach: Atlassian's MCP server (the `atlassian` plugin, or Atlassian's remote server added with `claude mcp add`), or the Atlassian command-line tool `acli`. Use one of them, not both: two copies of the same tools cost context on every turn.
- Read: the issue read tool with its comments, links and labels. Comments outrank the description.
- Next: a JQL search, for example `project = ABC AND statusCategory = "To Do" ORDER BY Rank ASC`. Rank is the board's own order.
- Move: a transition, by the transition id the issue offers in its current state. Read the issue's transitions first; ids differ per workflow.
- Merge closes it only when the project has the development integration with smart commits, or an automation rule. Otherwise move it by hand after the merge.

## Linear

- Reach: Linear's MCP server (remote, OAuth) or the Linear API with a key kept outside the repository.
- Read: the issue with its comments, labels, relations and project.
- Next: the team's workflow state that the profile names, then the order the profile names (priority, then the view's manual order).
- Move: set the issue's state by its name in that team's workflow. Each team has its own states.
- A pull request whose branch or body names the issue key moves it automatically when the GitHub or GitLab integration is on.

## GitHub Issues

- Reach: the `gh` command-line tool. It adds nothing to the start-up prompt, unlike an MCP server.
- Read: `gh issue view <n> --comments`, or `gh issue view <n> --json title,body,labels,assignees,comments,state`.
- Next, with a Projects board: `gh project item-list <project number> --owner <owner> --format json`, after `gh auth refresh -s project`. Without a board, the profile names the order, for example a priority label and then the oldest first: `gh issue list --state open --label p1 --search "sort:created-asc"`.
- States: GitHub has only open and closed. Map In Progress and In Review to a Projects status field (`gh project item-edit`) or to labels (`gh issue edit <n> --add-label in-progress --remove-label todo`).
- Assign: `gh issue edit <n> --add-assignee @me`. Comment: `gh issue comment <n> --body-file <file>`.
- "Closes #<n>" in the pull request body closes the issue when the pull request merges into the default branch. On another base branch it does not, so close it by hand after the merge.

## GitLab

- Reach: the `glab` command-line tool, or GitLab's MCP server.
- Read: `glab issue view <n> --comments`. Comment: `glab issue note <n> -m "<text>"`.
- States and order: labels or the issue board's lists, as the profile says. `glab issue update <n> --label <add> --unlabel <remove>` moves a ticket between label lists.
- "Closes #<n>" in a merge request description closes the issue when it merges into the default branch.

## Other trackers

Azure Boards, YouTrack, Asana, ClickUp, Trello, Notion and others: use their MCP server or command-line tool, and write in the profile the exact command or tool for each of the six actions. Run each once on a real ticket during the first run, before relying on it.

## No tracker

Keep the tickets in a file in the repository, for example `TICKETS.md`: one heading per ticket with its key, then lines for state, labels and assignee, and comments as dated lines under it. "Next" is the first ticket in the file whose state is To Do. A move or a comment is an edit to that file, committed with the ticket's first commit or its last.
