from panda3d.core import Vec3

from game.conversation import Line
from game.talk import TalkPlot
from game.usable import Usable


class Chat:
    def __init__(self, couple, person, opening, answers, parting):
        self.couple, self.person = couple, person
        self.opening, self.answers, self.parting = opening, dict(answers), parting
        self.met = False
        self.usable = None


class ChitChat(TalkPlot):
    def __init__(self, mission, chats):
        super().__init__(mission, None)
        self.chats = chats
        self.chat = None
        self.farewell = "Enjoy the ball."
        self.shoulder_height = Vec3(0, 0, 1.2)
        for chat in chats:
            chat.usable = Usable(f"E     talk to the {chat.person.character.title.lower()}", chat.person.place + self.shoulder_height, lambda chat=chat: self.start(chat))
            chat.usable.reach = 1.8

    @property
    def usables(self):
        return [chat.usable for chat in self.chats]

    def advance(self, dt, intent):
        masquerade = self.mission.masquerade
        welcome = masquerade.masked and not masquerade.alarm_raised and not self.mission.battle.hero_hunted
        for chat in self.chats:
            chat.usable.place = chat.person.place + self.shoulder_height
            chat.usable.available = welcome and not chat.couple.secretive
        self.stage(dt, intent)

    def start(self, chat):
        self.chat, self.partner = chat, chat.person
        chat.couple.visited = chat.person
        self.stage = self.listen
        if not chat.answers:
            self.begin([chat.parting])
            return
        self.begin([] if chat.met else [chat.opening], self.questions)
        chat.met = True

    @property
    def questions(self):
        return [*self.chat.answers, self.farewell]

    def listen(self, dt, intent):
        choice = self.converse(dt, intent)
        if choice == self.farewell:
            self.finish()
        elif choice:
            answer = self.chat.answers.pop(choice)
            self.begin([answer], self.questions if self.chat.answers else ())

    def player_intent(self, intent):
        intent = super().player_intent(intent)
        if self.conversation and self.conversation.finished:
            self.finish()
        return intent

    def finish(self):
        self.end_talk()
        self.chat.couple.visited = None
        self.stage = self.rest


class ChatLines:
    def __init__(self):
        self.lord, self.lady = "Masked lord", "Masked lady"

    def lord_parting(self):
        return Line(self.lord, "You must excuse me. If I talk to one man all night, people will think it is business.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")

    def lady_parting(self):
        return Line(self.lady, "Run along, darling. We have used up all our secrets.", "curtsey", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3")

    def lords(self):
        return [
            (Line(self.lord, "A splendid evening. I have lost forty silver at cards and nobody has been stabbed.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Where is the Duke?": Line(self.lord, "Upstairs, choosing a coat. He will come down when enough people are waiting for him.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "You play cards here?": Line(self.lord, "Only with the Synod. They pay their debts. Usually with somebody else's money.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lord, "Do I know you? You stand like a soldier.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "I dance like one, too.": Line(self.lord, "Ha! Then stay away from my wife's feet.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "You are mistaken.": Line(self.lord, "Of course I am. Tonight everyone is. That is what the masks are for.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lord, "Have you looked up? The ceiling cost more than the plague houses.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Who paid for it?": Line(self.lord, "The Duke, out of his own purse. So he says.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", lie=True),
                "And the sick?": Line(self.lord, "The sick have a ceiling as well. It is called the sky.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lord, "The Greying? My good man, that is a disease of the poor.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "It took a Warden last month.": Line(self.lord, "Then he must have been a poor Warden. Forgive me. It is the wine talking.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "Are you not afraid of it?": Line(self.lord, "Me? Not in the least.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", lie=True),
            }),
            (Line(self.lord, "Try the pig. It lived better than most people in Lower Esk.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "I am not hungry.": Line(self.lord, "Nobody here is. That is why there is so much of it.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "Is the food safe?": Line(self.lord, "The Duke has a man who tastes everything. This is his third man.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lord, "I supply the Crown with boots. Forty thousand feet, sir. War is a wonderful thing for feet.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Are they good boots?": Line(self.lord, "The very best.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", lie=True),
                "And if the war ends?": Line(self.lord, "Heaven forbid. I have only just bought the tannery.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lord, "Whisper it, but there are rebels in the city.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Here, at the ball?": Line(self.lord, "Here? Impossible. They would never get past the front door.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "What do they want?": Line(self.lord, "Bread, I believe. And our heads. In that order.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lord, "I should not be talking to strangers tonight.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Why not?": Line(self.lord, "Because one of them writes letters. Now please, admire the ceiling and move along.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "Then talk about the weather.": Line(self.lord, "Cold, with a chance of hanging. Good evening.", "bow", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
        ]

    def ladies(self):
        return [
            (Line(self.lady, "Oh, a new mask! Turn round, let me look at you.", "curtsey", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Who else is here tonight?": Line(self.lady, "Two of the Synod, a banker, and four husbands who think their wives are at home.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "I prefer to stand in corners.": Line(self.lady, "So do spies, darling. Stand in the middle. Nobody looks there.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lady, "If you are going to ask me to dance, my feet are already bleeding.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "I only want to talk.": Line(self.lady, "How refreshing. Nobody comes here to talk. They come to be overheard.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "Then rest them.": Line(self.lady, "In front of the Duchess? She has been standing since noon, out of spite.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lady, "This hall has nineteen windows. I counted. It was that or listen to my husband.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "What did he say?": Line(self.lady, "That we are not in debt.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3", lie=True),
                "And how many doors?": Line(self.lady, "Two to the hall, one to the terrace, and the great one to the foyer. Are you planning to leave us?", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lady, "They closed another street today. All of them grey by the evening.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Where?": Line(self.lady, "Lower Esk. My maid lived there. I gave her the day off, for the funeral.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "Does nobody help them?": Line(self.lady, "The Church prays for them. From a distance.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lady, "Is it true that Wardens never sleep?", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "They sleep badly.": Line(self.lady, "You say that as if you knew one. How thrilling.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "I never met one.": Line(self.lady, "Lucky man. They have such cold hands.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lady, "My brother joined the Lantern Order. He came back with iron in his spine and nothing to say.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Do you still see him?": Line(self.lady, "He guards a door somewhere. He did not know my name.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "I am sorry.": Line(self.lady, "Don't be. The family received a medal, and a very good table tonight.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lady, "The kitchen is in a mood tonight. Someone touched the cook's knives.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "Is she dangerous?": Line(self.lady, "She has a voice that stops horses. Never go in there without knocking.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "Where is the kitchen?": Line(self.lady, "At the end of the hall, behind the last door. Follow the smell of pig.", "talk", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
            (Line(self.lady, "You were listening to us. Don't deny it.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"), {
                "I was admiring the window.": Line(self.lady, "It is the middle of the night. There is nothing in the window but you.", "titter", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
                "Everyone listens here.": Line(self.lady, "True. That is why we only say important things quietly.", "whisper", mp3="acts/act1/ravenmoor_abbey/resources/disturb.mp3"),
            }),
        ]
