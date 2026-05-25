from sqlalchemy.orm import Session

from knowledge_compound_os.models import Article, ArticleTopic, Topic


class TopicService:
    def attach_topics(self, db: Session, article: Article, topic_names: list[str]) -> list[Topic]:
        topics: list[Topic] = []
        for raw_name in topic_names:
            name = raw_name.strip()
            if not name:
                continue
            topic = db.query(Topic).filter(Topic.name == name).one_or_none()
            if topic is None:
                topic = Topic(name=name)
                db.add(topic)
                db.flush()
            exists = (
                db.query(ArticleTopic)
                .filter(ArticleTopic.article_id == article.id, ArticleTopic.topic_id == topic.id)
                .one_or_none()
            )
            if exists is None:
                db.add(ArticleTopic(article_id=article.id, topic_id=topic.id))
            topics.append(topic)
        db.commit()
        return topics

