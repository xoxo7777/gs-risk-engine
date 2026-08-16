# Build stage
FROM eclipse-temurin:17-jdk-alpine AS builder
WORKDIR /app
COPY build.gradle settings.gradle ./
COPY src ./src

RUN apk add --no-cache curl && \
    curl -fsSL https://services.gradle.org/distributions/gradle-8.6-bin.zip -o gradle.zip && \
    unzip gradle.zip -d /opt && \
    rm gradle.zip

ENV PATH="/opt/gradle-8.6/bin:${PATH}"
RUN gradle bootJar --no-daemon

# Runtime stage
FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
COPY --from=builder /app/build/libs/*.jar app.jar
RUN chown appuser:appgroup app.jar
USER appuser
EXPOSE 8080
ENTRYPOINT ["java", "-Xmx512m", "-Xms256m", "-jar", "app.jar"]
