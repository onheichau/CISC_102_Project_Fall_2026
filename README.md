# Demo Video
https://www.youtube.com/watch?v=ZialWFGZIEQ

# Blackjack Count Trainer

Blackjack Count Trainer is an interactive Python and Pygame simulator for learning the Hi-Lo card count. It starts with one card at a time, builds up to keeping a count across blackjack hands, and finishes with the true count. The computer deals and plays both hands so learners can focus on the count.

## Run locally

Use Python 3.10 or newer on a computer with a graphical display.

On macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows:

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe app.py
```

## Lesson 0: Start here

Learn the three Hi-Lo tags and work through a short example on the opening screen. The two buttons open chapters from [Blackjack Apprenticeship's beginner video](https://www.youtube.com/watch?v=WkGldDHLb5k):

- [Hi-Lo basics at 1:20](https://www.youtube.com/watch?v=WkGldDHLb5k&t=80s) explains the three rank groups.
- [Practice rounds at 4:50](https://www.youtube.com/watch?v=WkGldDHLb5k&t=290s) shows the count changing as cards are dealt.

## Four practice lessons

| Lesson | What the learner does |
| --- | --- |
| **Card values** | Choose the Hi-Lo tag for one card. Ranks 2–6 are +1, 7–9 are 0, and 10 through ace are −1. |
| **Running count** | Reveal five cards one at a time, starting at zero. Use multiple choice to check the total and see the contribution of each card. |
| **Dealer challenge** | Deal from a four-deck shoe. Track every face-up card and type the cumulative count after each hand. |
| **True count** | Divide the running count by the displayed number of decks remaining. The examples use whole numbers so beginners can focus on the calculation. |

### Move to the next lesson

The progress indicator shows how many correct answers you have toward the five-answer goal. After you reach the goal in **Card values**, **Running count**, or **Dealer challenge**, select **Next lesson**. After five correct answers in **True count**, select **Back to start**. Your progress stays available as you switch lessons during the session.

### How to win the challenge

Enter the correct running count after **five consecutive hands**. The dealer lesson uses a streak goal. After a wrong answer, the streak resets and the feedback shows the correct count. Since the same shoe continues, carry that count into the next hand. When the shoe runs low, choose **New shoe** to reset the count to zero and begin a fresh challenge. You can continue practising after winning.

Use the mouse or press **0–4** to change lessons and **Tab** to move between controls. Press **Enter** to submit a typed answer or activate a focused button. Press **Esc** to exit.

## How it works

- `counting.py` models cards, the shuffled shoe, Hi-Lo values, hand totals, and the streak. The dealer draws from the same shoe without replacement. Both computer hands hit below 17 and stand on 17. The practice table reveals the dealer’s hole card before asking for the answer.
- `app.py` uses Pygame to draw the hands, reveal cards at intervals, handle input, and report what each card contributed. A face-down card contributes when it turns face up.
- The dealer displays the running total after an answer. That gives the learner a correct starting point for the next hand while keeping the challenge answer hidden during play.

## Lessons learned

I started from scratch with card counting. I learned the three Hi-Lo values first, then practised keeping a running count across hands and calculating the true count. Breaking it down into small steps helped me figure out how to teach myself a topic I had only seen in movies. I started this as a course assignment, and I'm glad it gave me a chance to learn something I thought was cool and to get better at learning on my own.

Most of my development time went into the GUI. I had to think about when a card should appear, when the user should be able to answer, and how to show where a count went wrong. Working through those details gave me more practice finding what I needed in the Pygame documentation and checking it against a small example before using it in the app.

## Opportunities

I would add a reveal-speed setting and a way to replay a missed hand. A learner could slow down, see the running total after each card, and try the same hand again. I would also add examples with partial decks remaining once the learner is comfortable with whole-number true counts.

For my next project, I want to get faster at reading library documentation. I would look up how the library handles input and timing earlier and try those features in a small prototype. That would give me more time to practise the topic myself and spot the parts a beginner might find confusing.

## Wins

I'm proud that I built a Python app people can use outside the terminal. It's a small toy project, and seeing the cards turn over, the count feedback appear, and the next lesson unlock made it feel like a complete app. The five-hand challenge is my favourite part because it gives the learner a concrete goal they can work toward.

I also came away with a different view of card counting. Movies made it seem like a skill reserved for geniuses. Once I learned the three Hi-Lo values and started counting one card at a time, I realized the basics are something an average person can learn with practice.

## Resources

- [Hi-Lo card counting rules](https://wizardofodds.com/games/blackjack/card-counting/high-low/)
- [Pygame documentation](https://www.pygame.org/docs/)
- [Bundled DejaVu font license](assets/LICENSE_DEJAVU)

## AI disclosure

I used generative AI tools (ChatGPT and Codex) to help build and debug the app, including its graphical interface, and to understand the basics of Hi-Lo card counting. I also used them to check the README’s grammar and make the English clearer and more natural.
