package vn.oralexam.backend.DTO.response;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.UUID;

public record MaeStatisticsResponse(
        int totalRecords,
        int reviewedCount,
        int needsReviewCount,
        Double mae,
        Double bias,
        Double rmse,
        Double maxDeviation,
        Double agreementWithin05Rate,
        Double agreementWithin10Rate,
        List<MaeBucket> distribution,
        List<CourseMaeBreakdown> byCourse,
        List<ScorePair> pairs
) {
    public record MaeBucket(
            String label,
            int count,
            double percent
    ) {
    }

    public record CourseMaeBreakdown(
            UUID courseId,
            String courseCode,
            String courseName,
            int reviewedCount,
            double mae,
            double bias,
            double agreementWithin10Rate
    ) {
    }

    public record ScorePair(
            UUID recordId,
            String studentName,
            String courseCode,
            String questionTitle,
            double aiScore,
            double instructorScore,
            double diff,
            double absDiff,
            OffsetDateTime reviewedAt
    ) {
    }
}
